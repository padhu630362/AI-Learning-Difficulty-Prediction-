import os
import re
import json
import uuid
import logging
from datetime import datetime
from backend.models.academic import Topic, Subject, PracticeQuizSession, PracticeQuizAttempt
from backend.extensions import db
from backend.services.code_executor import CodeExecutor, normalize_output, get_compiler_status

logger = logging.getLogger(__name__)

# Supported models verified accessible with the Google Gemini API key
GEMINI_MODEL_CHAIN = [
    "models/gemini-3-flash-preview",
    "models/gemini-3.1-flash-lite",
    "models/gemini-3.1-flash-lite-preview",
    "models/gemini-3.5-flash",
    "models/gemma-4-31b-it"
]


class GeminiQuizError(Exception):
    """Structured error for Gemini AI practice quiz generation."""
    def __init__(self, category, message, status_code=500):
        super().__init__(message)
        self.category = category
        self.message = message
        self.status_code = status_code

    def to_dict(self):
        return {
            'error': self.message,
            'category': self.category
        }


def _classify_gemini_error(exc):
    """Classifies model client/server errors without exposing keys or technical exception names to students."""
    err_str = str(exc)

    if "401" in err_str or "API_KEY_INVALID" in err_str or "unauthenticated" in err_str.lower():
        return GeminiQuizError(
            category="AUTH_CONFIGURATION_ERROR",
            message="Practice quiz service configuration error. Please contact the administrator.",
            status_code=401
        )
    elif "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "quota" in err_str.lower():
        return GeminiQuizError(
            category="SERVICE_BUSY",
            message="Practice quiz generation is experiencing high volume. Please wait a moment and try again.",
            status_code=429
        )
    elif "503" in err_str or "UNAVAILABLE" in err_str or "high demand" in err_str.lower():
        return GeminiQuizError(
            category="SERVICE_TEMPORARILY_UNAVAILABLE",
            message="The practice quiz generation service is temporarily unavailable. Please retry in a few moments.",
            status_code=503
        )
    elif "504" in err_str or "DEADLINE_EXCEEDED" in err_str or "timeout" in err_str.lower():
        return GeminiQuizError(
            category="GENERATION_TIMEOUT",
            message="Practice quiz generation took longer than expected. Please try generating with fewer questions.",
            status_code=504
        )
    elif "404" in err_str or "NOT_FOUND" in err_str:
        return GeminiQuizError(
            category="MODEL_UPDATING",
            message="The quiz generation model is currently updating. Please try again shortly.",
            status_code=404
        )
    else:
        return GeminiQuizError(
            category="GENERATION_ERROR",
            message="Unable to generate the practice quiz at this time. Please try again.",
            status_code=500
        )


def _get_gemini_client():
    """Initializes and returns the official Google GenAI Client securely."""
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key or api_key.strip() == '' or api_key == 'your_gemini_api_key_here':
        raise GeminiQuizError(
            category="GEMINI_KEY_MISSING",
            message="GEMINI_API_KEY is not configured in backend/.env. Please configure your Google Gemini API key to enable AI practice quiz generation.",
            status_code=500
        )

    try:
        from google import genai
        from google.genai import types
        # 30-second timeout per model attempt
        return genai.Client(api_key=api_key.strip(), http_options=types.HttpOptions(timeout=30000))
    except ImportError as imp_err:
        import sys
        logger.error(f"ImportError in _get_gemini_client: {imp_err}, sys.executable={sys.executable}")
        raise GeminiQuizError(
            category="SDK_MISSING",
            message=f"Official google-genai SDK import error: {imp_err}",
            status_code=500
        )
    except Exception as e:
        raise _classify_gemini_error(e)


QUIZ_SCHEMA_EXAMPLE = """[
  {
    "id": 1,
    "question_type": "mcq",
    "question": "Question text...",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_option": "A",
    "marks": 1,
    "explanation": "Clear explanation of the correct concept."
  },
  {
    "id": 2,
    "question_type": "short_answer",
    "question": "Concise concept question...",
    "acceptable_answers": ["Answer", "alternative answer"],
    "keywords": ["keyword1", "keyword2"],
    "sample_answer": "Sample concise answer",
    "marks": 2,
    "explanation": "Explanation..."
  },
  {
    "id": 3,
    "question_type": "descriptive",
    "question": "Detailed architectural or theoretical question...",
    "sample_answer": "Comprehensive answer text...",
    "key_points": ["Key concept 1", "Key concept 2"],
    "marks": 5,
    "explanation": "Detailed theoretical breakdown..."
  },
  {
    "id": 4,
    "question_type": "programming",
    "question": "Problem Title",
    "problem_statement": "Full problem description...",
    "input_format": "Input specification...",
    "output_format": "Output specification...",
    "constraints": "1 <= N <= 1000",
    "supported_languages": ["python", "java", "c", "cpp"],
    "starter_code": {
      "python": "import sys\\n\\ndef solve():\\n    # Read input from sys.stdin\\n    pass\\n\\nif __name__ == '__main__':\\n    solve()",
      "cpp": "#include <iostream>\\nusing namespace std;\\n\\nint main() {\\n    return 0;\\n}",
      "c": "#include <stdio.h>\\n\\nint main() {\\n    return 0;\\n}",
      "java": "import java.util.Scanner;\\n\\npublic class Solution {\\n    public static void main(String[] args) {\\n    }\\n}"
    },
    "sample_test_cases": [
      {"input": "3\\n1 2 3", "output": "6", "explanation": "1 + 2 + 3 = 6"}
    ],
    "hidden_test_cases": [
      {"input": "4\\n5 5 5 5", "output": "20"},
      {"input": "1\\n100", "output": "100"}
    ],
    "marks": 10,
    "explanation": "Algorithmic analysis and complexity overview."
  }
]"""


def _build_quiz_prompt(subject_name, topic_name, topic_desc, diff_label, count, question_type="mixed"):
    """
    Builds a targeted prompt for Gemini supporting MCQ, Short Answer, Descriptive, and Programming.
    """
    if question_type == "mcq":
        type_instructions = f"Generate {count} multiple-choice questions (MCQs). Every question must have question_type='mcq', exactly 4 options labeled A, B, C, D, a single correct_option ('A', 'B', 'C', or 'D'), and marks=1."
    elif question_type == "short_answer":
        type_instructions = f"Generate {count} short-answer conceptual questions. Every question must have question_type='short_answer', question text, acceptable_answers (list of 2-4 acceptable word/phrase variants), keywords (list of key terms), sample_answer, and marks=2."
    elif question_type == "descriptive":
        type_instructions = f"Generate {count} descriptive analytical questions. Every question must have question_type='descriptive', question text, sample_answer (detailed explanation), key_points (list of 3-5 core concepts required in the answer), and marks=5."
    elif question_type == "programming":
        type_instructions = f"Generate {count} algorithmic programming challenges with question_type='programming', problem_statement, input_format, output_format, constraints, supported_languages, starter_code for python/cpp/c/java, sample_test_cases, hidden_test_cases, and marks=10."
    else:
        type_instructions = f"Generate a balanced practice quiz of {count} questions covering multiple pedagogical formats: Multiple Choice Questions (question_type='mcq', marks=1), Short Answer Questions (question_type='short_answer', marks=2), Descriptive Concept Questions (question_type='descriptive', marks=5), and Practical Programming Challenge (question_type='programming', marks=10)."

    prompt = (
        f"You are a distinguished university professor and computer science educator in {subject_name}.\n"
        f"Generate a {count}-question practice assessment for undergraduate students on the topic '{topic_name}'.\n\n"
        f"Subject: {subject_name}\n"
        f"Topic: {topic_name}\n"
        f"Topic Context: {topic_desc or 'Core curriculum subject topic'}\n"
        f"Difficulty Level: {diff_label}\n"
        f"Requested Question Count: {count}\n"
        f"Question Type Mode: {question_type}\n\n"
        f"PEDAGOGICAL FORMAT REQUIREMENTS:\n"
        f"{type_instructions}\n\n"
        f"All programming challenges must use standard input (stdin) and standard output (stdout) so they can be run and tested automatically across Python, Java, C, and C++.\n\n"
        f"OUTPUT FORMAT REQUIREMENTS:\n"
        f"Return ONLY a valid JSON array of objects. Do not include introductory text or commentary.\n"
        f"Schema for questions:\n"
        f"{QUIZ_SCHEMA_EXAMPLE}\n"
    )
    return prompt


def generate_ai_practice_quiz(topic_id, subject_id=None, difficulty="Medium", question_count=5, student_id=None, question_type="mixed"):
    """
    Generates genuine Gemini-powered practice questions across MCQ, Short Answer, Descriptive, and Programming formats.
    Validates structure, stores full answer keys securely in MongoDB,
    and returns sanitized questions (without hidden answers or test cases) for student attempt.
    """
    topic = db.session.get(Topic, int(topic_id))
    if not topic:
        raise GeminiQuizError("TOPIC_NOT_FOUND", "Specified academic topic was not found.", 404)

    subject = db.session.get(Subject, int(subject_id)) if subject_id else topic.subject
    if not subject:
        raise GeminiQuizError("SUBJECT_NOT_FOUND", "Specified subject was not found.", 404)

    # Validate student authorization for private subjects
    if student_id and subject.student_id and subject.student_id != student_id:
        raise GeminiQuizError("UNAUTHORIZED_SUBJECT", "Unauthorized to access this student curriculum module.", 403)

    topic_name = topic.name
    subject_name = subject.name
    diff_label = (difficulty or "Medium").capitalize()
    if diff_label not in ["Easy", "Medium", "Hard"]:
        diff_label = "Medium"

    count = int(question_count or 5)
    if count < 1:
        count = 3
    elif count > 10:
        count = 10

    q_type = str(question_type or "mixed").strip().lower()
    if q_type not in ["mixed", "mcq", "short_answer", "descriptive", "programming"]:
        q_type = "mixed"

    client = _get_gemini_client()
    from google.genai import types

    prompt = _build_quiz_prompt(subject_name, topic_name, topic.description, diff_label, count, q_type)

    last_error = None
    successful_model = None
    raw_response_text = None

    for model_name in GEMINI_MODEL_CHAIN:
        logger.info(f"Attempting AI quiz generation with Gemini model: {model_name}...")
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3
                )
            )
            if res and res.text:
                raw_response_text = res.text.strip()
                successful_model = model_name
                logger.info(f"AI Quiz generated successfully using model: {model_name}")
                break
        except Exception as err:
            logger.warning(f"Gemini model {model_name} failed: {type(err).__name__} - {err}")
            last_error = err

    if not raw_response_text:
        if last_error:
            raise _classify_gemini_error(last_error)
        raise GeminiQuizError("GEMINI_EMPTY_RESPONSE", "Gemini returned an empty response. Please retry.", 500)

    # Robustly find and clean JSON content
    text = (raw_response_text or '').strip()

    # Search for markdown json fences anywhere in response
    fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        b_start = text.find('[')
        b_end = text.rfind(']')
        if b_start != -1 and b_end != -1 and b_end > b_start:
            text = text[b_start:b_end + 1].strip()
        else:
            c_start = text.find('{')
            c_end = text.rfind('}')
            if c_start != -1 and c_end != -1 and c_end > c_start:
                text = text[c_start:c_end + 1].strip()

    try:
        parsed_data = json.loads(text)
    except json.JSONDecodeError as json_err:
        logger.error(f"Failed to parse quiz JSON output: {json_err}. Raw text:\n{raw_response_text[:300]}")
        raise GeminiQuizError(
            category="GENERATION_FORMAT_ERROR",
            message="Unable to generate the practice quiz at this time. Please click Retry to regenerate.",
            status_code=500
        )

    # Unwrap if returned as an object { "questions": [...] }
    if isinstance(parsed_data, dict):
        parsed_questions = (
            parsed_data.get('questions') or
            parsed_data.get('quiz') or
            parsed_data.get('items') or
            parsed_data.get('data') or
            []
        )
    elif isinstance(parsed_data, list):
        parsed_questions = parsed_data
    else:
        parsed_questions = []

    if not isinstance(parsed_questions, list) or len(parsed_questions) == 0:
        raise GeminiQuizError(
            category="GENERATION_EMPTY_ERROR",
            message="Unable to generate practice quiz questions for this topic. Please try again.",
            status_code=500
        )

    # Validate each question structure and normalize
    validated_questions = []
    letters = ['A', 'B', 'C', 'D']

    for idx, q in enumerate(parsed_questions):
        qid = q.get('id') or (idx + 1)
        q_type_item = str(q.get('question_type') or 'mcq').lower().strip()
        q_text = (q.get('question') or q.get('title') or '').strip()
        expl = (q.get('explanation') or '').strip()

        if not q_text:
            continue

        if q_type_item == 'programming':
            problem_stmt = q.get('problem_statement') or q_text
            input_fmt = q.get('input_format') or "Standard Input"
            output_fmt = q.get('output_format') or "Standard Output"
            constraints = q.get('constraints') or "Standard execution limits apply"
            starter_code = q.get('starter_code') or {
                'python': 'import sys\n\ndef solve():\n    # Read from sys.stdin\n    pass\n\nif __name__ == "__main__":\n    solve()',
                'cpp': '#include <iostream>\nusing namespace std;\n\nint main() {\n    // Code here\n    return 0;\n}',
                'c': '#include <stdio.h>\n\nint main() {\n    // Code here\n    return 0;\n}',
                'java': 'import java.util.Scanner;\n\npublic class Solution {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n    }\n}'
            }
            sample_cases = q.get('sample_test_cases') or []
            hidden_cases = q.get('hidden_test_cases') or []

            # Ensure at least 1 sample case
            if not sample_cases and hidden_cases:
                sample_cases = [hidden_cases[0]]
            elif not sample_cases:
                sample_cases = [{'input': '1', 'output': '1', 'explanation': 'Sample case'}]

            # Ensure at least 1 hidden case
            if not hidden_cases:
                hidden_cases = [{'input': sc.get('input', ''), 'output': sc.get('output', '')} for sc in sample_cases]

            validated_questions.append({
                'id': qid,
                'question_type': 'programming',
                'question': q_text,
                'problem_statement': problem_stmt,
                'input_format': input_fmt,
                'output_format': output_fmt,
                'constraints': constraints,
                'supported_languages': ['python', 'java', 'c', 'cpp'],
                'starter_code': starter_code,
                'sample_test_cases': sample_cases,
                'hidden_test_cases': hidden_cases,
                'marks': int(q.get('marks') or 10),
                'explanation': expl or "Algorithmic optimization and test cases."
            })

        elif q_type_item == 'short_answer':
            acceptable = q.get('acceptable_answers') or [q.get('correct_answer') or q.get('sample_answer') or '']
            acceptable = [str(a).strip() for a in acceptable if str(a).strip()]
            keywords = q.get('keywords') or []
            sample_ans = q.get('sample_answer') or (acceptable[0] if acceptable else '')

            validated_questions.append({
                'id': qid,
                'question_type': 'short_answer',
                'question': q_text,
                'acceptable_answers': acceptable,
                'keywords': [str(k).strip() for k in keywords if str(k).strip()],
                'sample_answer': sample_ans,
                'marks': int(q.get('marks') or 2),
                'explanation': expl or f"Standard answer: {sample_ans}"
            })

        elif q_type_item == 'descriptive':
            sample_ans = q.get('sample_answer') or ''
            key_points = q.get('key_points') or []

            validated_questions.append({
                'id': qid,
                'question_type': 'descriptive',
                'question': q_text,
                'sample_answer': sample_ans,
                'key_points': [str(kp).strip() for kp in key_points if str(kp).strip()],
                'marks': int(q.get('marks') or 5),
                'explanation': expl or sample_ans
            })

        else:
            # Default to MCQ
            opts = q.get('options')
            c_opt = str(q.get('correct_option') or '').strip().upper()

            if not opts or not isinstance(opts, list) or len(opts) < 4:
                continue

            clean_opts = [str(o).strip() for o in opts[:4]]
            if len(clean_opts) < 4:
                continue

            if c_opt not in letters:
                for l_idx, opt_text in enumerate(clean_opts):
                    if c_opt.lower() == opt_text.lower():
                        c_opt = letters[l_idx]
                        break
            if c_opt not in letters:
                c_opt = 'A'

            validated_questions.append({
                'id': qid,
                'question_type': 'mcq',
                'question': q_text,
                'options': clean_opts,
                'correct_option': c_opt,
                'marks': int(q.get('marks') or 1),
                'explanation': expl or f"The designated correct concept is Option {c_opt}."
            })

    if len(validated_questions) < 1:
        raise GeminiQuizError(
            category="AI_VALIDATION_ERROR",
            message="Generated questions did not satisfy validation rules. Please retry.",
            status_code=500
        )

    # Create server-side session in MongoDB with complete answer keys
    session_id = str(uuid.uuid4())
    ai_model_name = successful_model.replace("models/", "") if successful_model else "gemini-3-flash-preview"

    quiz_session = PracticeQuizSession(
        session_id=session_id,
        student_id=student_id,
        subject_id=subject.id,
        topic_id=topic.id,
        difficulty=diff_label,
        question_count=len(validated_questions),
        ai_model=ai_model_name,
        questions_data=json.dumps(validated_questions),
        is_completed=False,
        created_at=datetime.utcnow()
    )
    db.session.add(quiz_session)
    db.session.commit()

    # Deliver sanitized questions to the student (WITHOUT correct answers or hidden test cases)
    sanitized_for_client = []
    for q in validated_questions:
        q_type_curr = q['question_type']
        client_q = {
            'id': q['id'],
            'question_type': q_type_curr,
            'question': q['question'],
            'marks': q.get('marks', 1)
        }
        if q_type_curr == 'mcq':
            client_q['options'] = q['options']
        elif q_type_curr == 'short_answer':
            client_q['placeholder'] = 'Type your concise answer here...'
        elif q_type_curr == 'descriptive':
            client_q['placeholder'] = 'Write your detailed explanation here...'
        elif q_type_curr == 'programming':
            client_q['problem_statement'] = q.get('problem_statement')
            client_q['input_format'] = q.get('input_format')
            client_q['output_format'] = q.get('output_format')
            client_q['constraints'] = q.get('constraints')
            client_q['supported_languages'] = q.get('supported_languages', ['python', 'java', 'c', 'cpp'])
            client_q['starter_code'] = q.get('starter_code', {})
            client_q['sample_test_cases'] = q.get('sample_test_cases', [])
            # NOTICE: hidden_test_cases is explicitly excluded!

        sanitized_for_client.append(client_q)

    # Provide compiler status so frontend knows which languages are fully executable locally
    compiler_env = get_compiler_status()

    return {
        'session_id': session_id,
        'title': f"Smart Practice Quiz: {topic_name}",
        'source': "AI-Powered Practice Generator",
        'ai_model': ai_model_name,
        'difficulty': diff_label,
        'question_type': q_type,
        'question_count': len(sanitized_for_client),
        'subject_id': subject.id,
        'subject_name': subject.name,
        'topic_id': topic.id,
        'topic_name': topic.name,
        'compiler_env': compiler_env,
        'questions': sanitized_for_client
    }


def grade_ai_practice_quiz(session_id, answers, student_id, study_time_minutes=15.0):
    """
    Grades submitted practice answers against the server-side session stored in MongoDB.
    Evaluates MCQs, short answers, descriptive answers, and runs code against hidden test cases.
    Records genuine practice attempt and returns question explanations and test case results.
    """
    if not session_id:
        raise GeminiQuizError("SESSION_MISSING", "Missing practice quiz session ID.", 400)

    session = PracticeQuizSession.query.filter_by(session_id=str(session_id)).first()
    if not session:
        raise GeminiQuizError("SESSION_NOT_FOUND", "Practice quiz session has expired or was not found. Please start a new quiz.", 404)

    if session.student_id and student_id and session.student_id != student_id:
        raise GeminiQuizError("UNAUTHORIZED_SESSION", "Unauthorized attempt to submit another student's quiz session.", 403)

    # Retrieve stored questions with answer key
    questions = []
    if session.questions_data:
        if isinstance(session.questions_data, list):
            questions = session.questions_data
        elif isinstance(session.questions_data, str):
            try:
                questions = json.loads(session.questions_data)
            except Exception:
                questions = []

    if not questions:
        raise GeminiQuizError("CORRUPT_SESSION", "Practice session data is corrupted. Please generate a new quiz.", 500)

    total_marks_possible = 0.0
    total_marks_earned = 0.0
    correct_count = 0
    review = []
    letters = ['A', 'B', 'C', 'D']

    for idx, q in enumerate(questions):
        qid = str(q.get('id') if q.get('id') is not None else (idx + 1))
        q_type = q.get('question_type', 'mcq')
        q_marks = float(q.get('marks') or (10.0 if q_type == 'programming' else (5.0 if q_type == 'descriptive' else (2.0 if q_type == 'short_answer' else 1.0))))
        total_marks_possible += q_marks

        raw_student_ans = answers.get(qid) if qid in answers else answers.get(str(idx))

        if q_type == 'programming':
            # Handle programming question evaluation
            student_lang = 'python'
            student_code = ''
            if isinstance(raw_student_ans, dict):
                student_lang = raw_student_ans.get('language', 'python')
                student_code = raw_student_ans.get('code', '')
            elif isinstance(raw_student_ans, str):
                student_code = raw_student_ans

            hidden_cases = q.get('hidden_test_cases') or q.get('sample_test_cases') or []
            eval_res = CodeExecutor.evaluate_test_cases(
                student_lang,
                student_code,
                hidden_cases,
                is_hidden=True
            )

            passed_ratio = (eval_res['passed'] / max(1, eval_res['total'])) if eval_res['total'] > 0 else 0.0
            marks_earned = round(passed_ratio * q_marks, 2)
            total_marks_earned += marks_earned
            is_correct = eval_res['all_passed']
            if is_correct:
                correct_count += 1

            review.append({
                'id': qid,
                'question_type': 'programming',
                'question': q.get('question'),
                'problem_statement': q.get('problem_statement'),
                'student_code': student_code,
                'language': student_lang,
                'execution_status': eval_res['status'],
                'test_cases_passed': eval_res['passed'],
                'total_test_cases': eval_res['total'],
                'percentage': eval_res['percentage'],
                'marks_obtained': marks_earned,
                'max_marks': q_marks,
                'is_correct': is_correct,
                'test_case_results': eval_res['results'],
                'sample_test_cases': q.get('sample_test_cases', []),
                'explanation': q.get('explanation') or 'Algorithmic test case review.'
            })

        elif q_type == 'short_answer':
            # Handle short answer evaluation
            student_text = str(raw_student_ans or '').strip()
            acceptable = q.get('acceptable_answers') or []
            keywords = q.get('keywords') or []
            sample_ans = q.get('sample_answer') or ''

            def _clean(s):
                return re.sub(r'[^a-z0-9]', '', str(s).lower())

            clean_student = _clean(student_text)
            matched = False

            # Check acceptable answers
            for acc in acceptable:
                if clean_student and _clean(acc) == clean_student:
                    matched = True
                    break
                if clean_student and len(clean_student) >= 4 and clean_student in _clean(acc):
                    matched = True
                    break

            # Keyword matching
            matched_keywords = 0
            for kw in keywords:
                if _clean(kw) in clean_student:
                    matched_keywords += 1

            if matched:
                score_fraction = 1.0
            elif keywords and len(keywords) > 0:
                score_fraction = min(1.0, round(matched_keywords / len(keywords), 2))
            elif clean_student and _clean(sample_ans) in clean_student:
                score_fraction = 1.0
            else:
                score_fraction = 0.0

            marks_earned = round(score_fraction * q_marks, 2)
            total_marks_earned += marks_earned
            is_correct = score_fraction >= 0.5
            if is_correct:
                correct_count += 1

            review.append({
                'id': qid,
                'question_type': 'short_answer',
                'question': q.get('question'),
                'student_answer': student_text or 'No answer provided',
                'sample_answer': sample_ans,
                'acceptable_answers': acceptable,
                'is_correct': is_correct,
                'marks_obtained': marks_earned,
                'max_marks': q_marks,
                'explanation': q.get('explanation') or f"Correct answer: {sample_ans}"
            })

        elif q_type == 'descriptive':
            # Handle descriptive answer evaluation
            student_text = str(raw_student_ans or '').strip()
            sample_ans = q.get('sample_answer') or ''
            key_points = q.get('key_points') or []

            # Check coverage of key points
            points_covered = []
            lower_student = student_text.lower()
            for kp in key_points:
                kp_words = [w for w in re.findall(r'\b\w{4,}\b', kp.lower())]
                matches = sum(1 for w in kp_words if w in lower_student)
                if matches >= max(1, len(kp_words) // 2):
                    points_covered.append(kp)

            word_count = len(student_text.split())
            if not student_text:
                score_fraction = 0.0
            elif key_points:
                base_fraction = len(points_covered) / max(1, len(key_points))
                length_boost = 0.2 if word_count >= 25 else 0.0
                score_fraction = min(1.0, round(base_fraction * 0.8 + length_boost, 2))
            else:
                score_fraction = 0.8 if word_count >= 20 else (0.4 if word_count >= 5 else 0.0)

            marks_earned = round(score_fraction * q_marks, 2)
            total_marks_earned += marks_earned
            is_correct = score_fraction >= 0.5
            if is_correct:
                correct_count += 1

            review.append({
                'id': qid,
                'question_type': 'descriptive',
                'question': q.get('question'),
                'student_answer': student_text or 'No answer provided',
                'sample_answer': sample_ans,
                'key_points': key_points,
                'key_points_covered': points_covered,
                'is_correct': is_correct,
                'marks_obtained': marks_earned,
                'max_marks': q_marks,
                'explanation': q.get('explanation') or sample_ans
            })

        else:
            # Standard MCQ evaluation
            correct_ans = str(q.get('correct_option', '')).strip().upper()
            raw_val = str(raw_student_ans or '').strip()
            q_options = q.get('options') or []

            student_choice_letter = raw_val.upper()
            if student_choice_letter not in letters:
                for l_idx, opt_text in enumerate(q_options):
                    if raw_val.lower() == str(opt_text).lower():
                        student_choice_letter = letters[l_idx]
                        break

            is_correct = (student_choice_letter == correct_ans)
            marks_earned = q_marks if is_correct else 0.0
            total_marks_earned += marks_earned
            if is_correct:
                correct_count += 1

            # Format human-readable answers
            if student_choice_letter in letters:
                s_idx = letters.index(student_choice_letter)
                s_text = q_options[s_idx] if s_idx < len(q_options) else ""
                student_display = f"Option {student_choice_letter}: {s_text}"
            elif raw_val:
                student_display = raw_val
            else:
                student_display = "No answer selected"

            if correct_ans in letters:
                c_idx = letters.index(correct_ans)
                c_text = q_options[c_idx] if c_idx < len(q_options) else ""
                correct_display = f"Option {correct_ans}: {c_text}"
            else:
                correct_display = correct_ans

            review.append({
                'id': qid,
                'question_type': 'mcq',
                'question': q.get('question'),
                'options': q_options,
                'student_answer': student_display,
                'student_option': student_choice_letter if student_choice_letter in letters else None,
                'correct_answer': correct_display,
                'correct_option': correct_ans,
                'is_correct': is_correct,
                'marks_obtained': marks_earned,
                'max_marks': q_marks,
                'explanation': q.get('explanation') or f"Correct answer is Option {correct_ans}."
            })

    total_questions = len(questions)
    percentage = round((total_marks_earned / max(1.0, total_marks_possible)) * 100.0, 1)
    is_pass = percentage >= 60.0

    # Record persistent practice attempt in MongoDB
    now = datetime.utcnow()
    attempt = PracticeQuizAttempt(
        session_id=session.session_id,
        student_id=student_id,
        subject_id=session.subject_id,
        topic_id=session.topic_id,
        title=f"AI Practice: {session.topic.name if session.topic else 'Curriculum Quiz'}",
        difficulty=session.difficulty or 'Medium',
        question_count=total_questions,
        correct_count=correct_count,
        score=round(total_marks_earned, 2),
        max_marks=round(total_marks_possible, 2),
        percentage=percentage,
        is_pass=is_pass,
        ai_model=session.ai_model or 'AI-Powered Learning',
        review_data=json.dumps(review),
        study_time_minutes=float(study_time_minutes or 15.0),
        created_at=now
    )
    db.session.add(attempt)

    session.is_completed = True
    db.session.commit()

    return {
        'attempt_id': attempt.id,
        'session_id': session.session_id,
        'topic_id': session.topic_id,
        'subject_id': session.subject_id,
        'total_questions': total_questions,
        'correct_count': correct_count,
        'marks_obtained': round(total_marks_earned, 2),
        'max_marks': round(total_marks_possible, 2),
        'percentage': percentage,
        'is_pass': is_pass,
        'difficulty': session.difficulty or 'Medium',
        'ai_model': session.ai_model or 'AI-Powered Learning',
        'review': review,
        'study_time_minutes': float(study_time_minutes or 15.0),
        'completed_at': now.isoformat(),
        'message': f"Practice quiz completed! Score: {round(total_marks_earned, 1)}/{round(total_marks_possible, 1)} ({percentage}%)."
    }
