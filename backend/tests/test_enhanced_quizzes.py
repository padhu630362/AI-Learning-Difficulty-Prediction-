import json
import pytest
from backend.extensions import db
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, PracticeQuizSession, PracticeQuizAttempt, StudentInstructorAssignment
from backend.services.quiz_service import grade_ai_practice_quiz
from backend.services.code_executor import CodeExecutor

@pytest.fixture
def test_setup(client, users, tokens):
    student = User.query.get(users['student1']['id'])
    instructor = User.query.get(users['instructor']['id'])

    student_token = tokens['student1']
    instructor_token = tokens['instructor']

    # Ensure subject and topic exist
    subject = Subject.query.filter_by(instructor_id=instructor.id).first()
    if not subject:
        subject = Subject(
            name="Computer Science 101",
            code="CS101",
            instructor_id=instructor.id,
            description="Foundations of Computer Science"
        )
        db.session.add(subject)
        db.session.commit()

    topic = Topic.query.filter_by(subject_id=subject.id).first()
    if not topic:
        topic = Topic(
            subject_id=subject.id,
            name="Algorithms & Complexity",
            order_index=1,
            description="Algorithmic problem solving and analysis"
        )
        db.session.add(topic)
        db.session.commit()

    # Ensure instructor is assigned to student
    assign = StudentInstructorAssignment.query.filter_by(student_id=student.id, instructor_id=instructor.id).first()
    if not assign:
        assign = StudentInstructorAssignment(student_id=student.id, instructor_id=instructor.id)
        db.session.add(assign)
        db.session.commit()

    return {
        'student': student,
        'student_token': student_token,
        'instructor': instructor,
        'instructor_token': instructor_token,
        'subject': subject,
        'topic': topic
    }

def test_code_executor_integration():
    """Verify CodeExecutor compiles and runs Python code against test cases."""
    code = "import sys\nlines = sys.stdin.read().split()\nif lines:\n    print(int(lines[0]) * 2)"
    cases = [
        {'input': '5', 'output': '10'},
        {'input': '12', 'output': '24'}
    ]
    res = CodeExecutor.evaluate_test_cases('python', code, cases, is_hidden=False)
    assert res['all_passed'] is True
    assert res['passed'] == 2
    assert res['total'] == 2

def test_grade_ai_practice_quiz_mixed(client, test_setup):
    """Verify grading for all 4 question types in AI Practice Quiz: MCQ, short_answer, descriptive, programming."""
    student = test_setup['student']
    subject = test_setup['subject']
    topic = test_setup['topic']

    session_id = "test-session-mixed-pytest-1"
    questions = [
        {
            'id': 1,
            'question_type': 'mcq',
            'question': 'What is the base of binary?',
            'options': ['2', '8', '10', '16'],
            'correct_option': 'A',
            'marks': 1,
            'explanation': 'Binary is base 2'
        },
        {
            'id': 2,
            'question_type': 'short_answer',
            'question': 'What data structure operates on LIFO principle?',
            'acceptable_answers': ['Stack'],
            'keywords': ['stack'],
            'sample_answer': 'Stack',
            'marks': 2,
            'explanation': 'Stack is Last-In First-Out'
        },
        {
            'id': 3,
            'question_type': 'descriptive',
            'question': 'Explain what a base case does in recursion.',
            'sample_answer': 'The base case provides a termination condition that stops recursion and prevents infinite loops.',
            'key_points': ['termination condition', 'prevents infinite', 'stops recursion'],
            'marks': 5,
            'explanation': 'Base case ensures termination.'
        },
        {
            'id': 4,
            'question_type': 'programming',
            'question': 'Print Square',
            'problem_statement': 'Read integer N and print N*N',
            'sample_test_cases': [{'input': '3', 'output': '9'}],
            'hidden_test_cases': [{'input': '4', 'output': '16'}, {'input': '5', 'output': '25'}],
            'marks': 10,
            'explanation': 'Square calculation'
        }
    ]

    sess = PracticeQuizSession(
        session_id=session_id,
        student_id=student.id,
        subject_id=subject.id,
        topic_id=topic.id,
        difficulty='Medium',
        question_count=4,
        ai_model='gemini-test',
        questions_data=json.dumps(questions),
        is_completed=False
    )
    db.session.add(sess)
    db.session.commit()

    answers = {
        '1': 'A',
        '2': 'stack',
        '3': 'The base case is a termination condition that stops recursion and prevents infinite execution.',
        '4': {
            'language': 'python',
            'code': 'n = int(input())\nprint(n * n)'
        }
    }

    result = grade_ai_practice_quiz(session_id, answers, student.id)
    assert result['is_pass'] is True
    assert result['marks_obtained'] >= 17.0
    assert len(result['review']) == 4
    assert result['review'][0]['is_correct'] is True
    assert result['review'][1]['is_correct'] is True
    assert result['review'][2]['is_correct'] is True
    assert result['review'][3]['is_correct'] is True
    assert result['review'][3]['test_cases_passed'] == 2

    # Cleanup
    PracticeQuizAttempt.query.filter_by(session_id=session_id).delete()
    PracticeQuizSession.query.filter_by(session_id=session_id).delete()
    db.session.commit()

def test_run_practice_code_api(client, test_setup):
    """Test POST /api/assessments/practice-quiz/run-code against sample test cases."""
    student = test_setup['student']
    subject = test_setup['subject']
    topic = test_setup['topic']

    session_id = "test-code-run-session-pytest-2"
    questions = [
        {
            'id': 1,
            'question_type': 'programming',
            'question': 'Sample Multiply',
            'sample_test_cases': [{'input': '3', 'output': '9'}],
            'hidden_test_cases': [{'input': '4', 'output': '16'}]
        }
    ]
    sess = PracticeQuizSession(
        session_id=session_id,
        student_id=student.id,
        subject_id=subject.id,
        topic_id=topic.id,
        difficulty='Medium',
        question_count=1,
        questions_data=json.dumps(questions),
        is_completed=False
    )
    db.session.add(sess)
    db.session.commit()

    # Run against sample cases
    res = client.post(
        '/api/assessments/practice-quiz/run-code',
        headers={'Authorization': f"Bearer {test_setup['student_token']}"},
        json={
            'session_id': session_id,
            'question_id': 1,
            'language': 'python',
            'code': 'n = int(input())\nprint(n * 3)'
        }
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data['type'] == 'sample_test_cases'
    assert data['result']['all_passed'] is True
    assert data['result']['passed'] == 1

    # Run custom input
    res_custom = client.post(
        '/api/assessments/practice-quiz/run-code',
        headers={'Authorization': f"Bearer {test_setup['student_token']}"},
        json={
            'session_id': session_id,
            'question_id': 1,
            'language': 'python',
            'code': 'print("Custom: " + input())',
            'custom_input': 'Hello123'
        }
    )
    assert res_custom.status_code == 200
    assert res_custom.get_json()['result']['stdout'].strip() == 'Custom: Hello123'

    # Cleanup
    PracticeQuizSession.query.filter_by(session_id=session_id).delete()
    db.session.commit()

def test_instructor_create_and_grade_multimodal_assessment(client, test_setup):
    """Test instructor creating multimodal assessment and manual grading of descriptive answer."""
    instructor = test_setup['instructor']
    student = test_setup['student']
    subject = test_setup['subject']

    # 1. Create assessment with 4 question types
    create_payload = {
        'subject_id': subject.id,
        'title': 'Multimodal Full Stack Assessment',
        'assessment_type': 'quiz',
        'max_marks': 25.0,
        'passing_marks': 10.0,
        'assessment_date': '2026-11-10',
        'target_student_id': student.id,
        'questions': [
            {
                'id': 1,
                'question_type': 'mcq',
                'question': 'Which is an immutable Python type?',
                'options': ['list', 'tuple', 'dict', 'set'],
                'correct_option': 'B',
                'marks': 2.0
            },
            {
                'id': 2,
                'question_type': 'short_answer',
                'question': 'What keyword defines a function in Python?',
                'acceptable_answers': ['def'],
                'sample_answer': 'def',
                'marks': 3.0
            },
            {
                'id': 3,
                'question_type': 'descriptive',
                'question': 'Explain the difference between deepcopy and shallow copy in Python.',
                'sample_answer': 'Shallow copy creates a new object but inserts references. Deep copy creates a new object and recursively copies all nested objects.',
                'key_points': ['references', 'nested objects', 'recursive'],
                'marks': 10.0
            },
            {
                'id': 4,
                'question_type': 'programming',
                'question': 'Sum of elements',
                'problem_statement': 'Calculate sum of space separated integers',
                'sample_test_cases': [{'input': '1 2 3', 'output': '6'}],
                'hidden_test_cases': [{'input': '10 20 30', 'output': '60'}],
                'marks': 10.0
            }
        ]
    }

    res_create = client.post(
        '/api/assessments',
        headers={'Authorization': f"Bearer {test_setup['instructor_token']}"},
        json=create_payload
    )
    assert res_create.status_code == 201
    created_assessment = res_create.get_json()['assessment']
    assess_id = created_assessment['id']

    # 2. Check student sanitized view (Hidden test cases and answers MUST NOT be visible)
    res_view = client.get(
        f'/api/assessments/{assess_id}',
        headers={'Authorization': f"Bearer {test_setup['student_token']}"}
    )
    assert res_view.status_code == 200
    student_q = res_view.get_json()['assessment']['questions']
    assert 'correct_option' not in student_q[0]
    assert 'hidden_test_cases' not in student_q[3]
    assert 'sample_test_cases' in student_q[3]

    # 3. Student runs code against sample test cases
    res_run = client.post(
        '/api/assessments/run-code',
        headers={'Authorization': f"Bearer {test_setup['student_token']}"},
        json={
            'assessment_id': assess_id,
            'question_id': 4,
            'language': 'python',
            'code': 'import sys\nprint(sum(map(int, sys.stdin.read().split())))'
        }
    )
    assert res_run.status_code == 200
    assert res_run.get_json()['result']['all_passed'] is True

    # 4. Student submits assessment
    submit_payload = {
        'answers': {
            '1': 'B',
            '2': 'def',
            '3': 'Shallow copy copies references, whereas deep copy recursively duplicates nested objects.',
            '4': {
                'language': 'python',
                'code': 'import sys\nprint(sum(map(int, sys.stdin.read().split())))'
            }
        },
        'study_time_minutes': 40.0
    }
    res_submit = client.post(
        f'/api/assessments/{assess_id}/submit',
        headers={'Authorization': f"Bearer {test_setup['student_token']}"},
        json=submit_payload
    )
    assert res_submit.status_code == 201
    submit_data = res_submit.get_json()
    result_id = submit_data['result']['id']
    # Since descriptive questions exist, status is pending_review
    assert submit_data['result']['completion_status'] == 'pending_review'

    # 5. Instructor reviews submissions and grades descriptive question
    res_grade = client.post(
        f'/api/assessments/results/{result_id}/grade',
        headers={'Authorization': f"Bearer {test_setup['instructor_token']}"},
        json={
            'question_scores': {
                '1': 2.0,
                '2': 3.0,
                '3': 9.5,
                '4': 10.0
            },
            'remarks': 'Outstanding performance! Deep understanding shown.'
        }
    )
    assert res_grade.status_code == 200
    grade_data = res_grade.get_json()['result']
    assert grade_data['marks_obtained'] == 24.5
    assert grade_data['percentage'] == 98.0
    assert grade_data['completion_status'] == 'completed'

    # Cleanup
    StudentAssessmentResult.query.filter_by(assessment_id=assess_id).delete()
    Assessment.query.filter_by(id=assess_id).delete()
    db.session.commit()
