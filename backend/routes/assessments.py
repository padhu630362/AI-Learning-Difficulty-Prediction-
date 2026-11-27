import io
import csv
import json
import re
from datetime import datetime
from flask import Blueprint, request, jsonify, Response
from backend.extensions import db
from backend.models.academic import Assessment, StudentAssessmentResult, Subject, Topic
from backend.models.user import User
from backend.utils.decorators import token_required, roles_required
from backend.services.alert_service import AlertService
from backend.services.code_executor import CodeExecutor, get_compiler_status, normalize_output

assessments_bp = Blueprint('assessments', __name__)


def sanitize_question_for_student(q, is_completed=False):
    """
    Sanitizes question data for students.
    NEVER leaks hidden test cases or unsubmitted answers.
    """
    if not isinstance(q, dict):
        return q

    q_type = str(q.get('question_type') or 'mcq').lower().strip()
    sanitized = {
        'id': q.get('id'),
        'question_type': q_type,
        'question': q.get('question') or q.get('text') or q.get('title') or '',
        'marks': float(q.get('marks') or (10.0 if q_type == 'programming' else (5.0 if q_type == 'descriptive' else (2.0 if q_type == 'short_answer' else 1.0))))
    }

    if q_type == 'programming':
        sanitized['problem_statement'] = q.get('problem_statement') or sanitized['question']
        sanitized['input_format'] = q.get('input_format') or 'Standard Input'
        sanitized['output_format'] = q.get('output_format') or 'Standard Output'
        sanitized['constraints'] = q.get('constraints') or ''
        sanitized['supported_languages'] = q.get('supported_languages') or ['python', 'java', 'c', 'cpp']
        sanitized['starter_code'] = q.get('starter_code') or {}
        sanitized['sample_test_cases'] = q.get('sample_test_cases') or []
        # HIDDEN TEST CASES ARE NEVER EXPOSED TO STUDENT
        if is_completed:
            sanitized['explanation'] = q.get('explanation') or ''

    elif q_type == 'short_answer':
        sanitized['placeholder'] = q.get('placeholder') or 'Type your concise answer here...'
        if is_completed:
            sanitized['acceptable_answers'] = q.get('acceptable_answers') or []
            sanitized['sample_answer'] = q.get('sample_answer') or ''
            sanitized['explanation'] = q.get('explanation') or ''

    elif q_type == 'descriptive':
        sanitized['placeholder'] = q.get('placeholder') or 'Write your detailed explanation here...'
        if is_completed:
            sanitized['sample_answer'] = q.get('sample_answer') or ''
            sanitized['key_points'] = q.get('key_points') or []
            sanitized['explanation'] = q.get('explanation') or ''

    else:
        # MCQ
        sanitized['options'] = q.get('options') or []
        if is_completed:
            sanitized['correct_option'] = q.get('correct_option') or q.get('correct_answer') or ''
            sanitized['explanation'] = q.get('explanation') or ''

    return sanitized


@assessments_bp.route('', methods=['GET'])
@token_required
def get_assessments():
    subject_id = request.args.get('subject_id')
    topic_id = request.args.get('topic_id')
    assessment_type = request.args.get('type')

    query = Assessment.query

    # If instructor, scope strictly to authorized subjects and assessments
    if request.current_user.role == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids
        assigned_student_ids = get_instructor_assigned_student_ids(request.current_user.id)
        auth_subjects = Subject.query.filter(
            (Subject.instructor_id == request.current_user.id) |
            (Subject.student_id.in_(assigned_student_ids))
        ).all()
        auth_subject_ids = [s.id for s in auth_subjects]

        if request.args.get('only_mine') == 'true':
            taught_ids = [s.id for s in auth_subjects if s.instructor_id == request.current_user.id]
            query = query.filter(Assessment.subject_id.in_(taught_ids))
        else:
            query = query.filter(
                (Assessment.subject_id.in_(auth_subject_ids)) |
                (Assessment.created_by == request.current_user.id)
            )

    if subject_id:
        query = query.filter_by(subject_id=int(subject_id))
    if topic_id:
        query = query.filter_by(topic_id=int(topic_id))
    if assessment_type:
        query = query.filter_by(assessment_type=assessment_type)

    assessments = query.order_by(Assessment.assessment_date.desc()).all()
    return jsonify({'assessments': [a.to_dict() for a in assessments]}), 200

@assessments_bp.route('/<int:assessment_id>', methods=['GET'])
@token_required
def get_assessment_detail(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404

    target_st = getattr(assessment, 'target_student_id', None)
    if request.current_user.role == 'student' and target_st is not None and target_st != request.current_user.id:
        return jsonify({'error': 'Unauthorized: This assessment was not assigned to you.'}), 403

    data = assessment.to_dict()
    # If student, sanitize questions based on completion status
    if request.current_user.role == 'student':
        sub = StudentAssessmentResult.query.filter_by(student_id=request.current_user.id, assessment_id=assessment.id).first()
        is_completed = bool(sub and sub.completion_status == 'completed')
        if data.get('questions'):
            data['questions'] = [sanitize_question_for_student(q, is_completed=is_completed) for q in data['questions']]
        data['my_submission'] = sub.to_dict() if sub else None
        data['compiler_env'] = get_compiler_status()

    # If instructor or admin, include submissions
    if request.current_user.role in ['instructor', 'admin']:
        if request.current_user.role == 'instructor':
            from backend.models.academic import is_instructor_authorized_for_subject
            if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
                return jsonify({'error': 'Unauthorized to view submissions for another instructor\'s assessment.'}), 403
        data['submissions'] = [r.to_dict() for r in assessment.results]
        data['compiler_env'] = get_compiler_status()
    return jsonify({'assessment': data}), 200

@assessments_bp.route('/<int:assessment_id>/submissions', methods=['GET'])
@token_required
@roles_required('instructor', 'admin')
def get_assessment_submissions(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
            return jsonify({'error': 'Unauthorized to view submissions for another instructor\'s assessment.'}), 403
    return jsonify({
        'assessment_id': assessment_id,
        'submissions': [r.to_dict() for r in assessment.results]
    }), 200


@assessments_bp.route('/<int:assessment_id>', methods=['DELETE'])
@token_required
@roles_required('instructor', 'admin')
def delete_assessment(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404

    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
            return jsonify({'error': 'Unauthorized to delete assessment for this subject.'}), 403

    StudentAssessmentResult.query.filter_by(assessment_id=assessment.id).delete()
    db.session.delete(assessment)
    db.session.commit()
    return jsonify({'message': 'Assessment and associated submissions deleted successfully.'}), 200

@assessments_bp.route('', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def create_assessment():
    data = request.get_json() or {}
    subject_raw = data.get('subject_id')
    topic_raw = data.get('topic_id')
    title = (data.get('title') or '').strip()
    assessment_type = (data.get('assessment_type') or 'quiz').strip().lower()
    max_marks = float(data.get('max_marks', 100.0) or 100.0)
    passing_marks = float(data.get('passing_marks', 40.0) or 40.0)
    weightage = float(data.get('weightage', 1.0) or 1.0)
    assessment_date_str = data.get('assessment_date')

    if not subject_raw or not title or not assessment_date_str:
        return jsonify({'error': 'Subject ID, title, and assessment date are required'}), 400

    try:
        subject_id = int(subject_raw)
    except (ValueError, TypeError):
        return jsonify({'error': 'A valid integer Subject ID is required'}), 400

    topic_id = None
    if topic_raw is not None and str(topic_raw).strip() != '':
        try:
            topic_id = int(topic_raw)
        except (ValueError, TypeError):
            topic_id = None

    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    # Security check: Instructor can only create assessments for subjects they teach or for assigned students
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, subject):
            return jsonify({'error': 'Unauthorized: You can only create assessments for subjects you instruct or for your assigned students.'}), 403

    if topic_id:
        topic = db.session.get(Topic, topic_id)
        if not topic or topic.subject_id != subject.id:
            return jsonify({'error': 'Specified topic does not belong to the selected subject.'}), 400

    if max_marks <= 0:
        return jsonify({'error': 'Maximum marks must be greater than 0'}), 400
    if passing_marks < 0 or passing_marks > max_marks:
        return jsonify({'error': 'Passing marks must be between 0 and maximum marks'}), 400

    try:
        assessment_date = datetime.strptime(assessment_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid assessment_date format. Use YYYY-MM-DD'}), 400

    instructions = (data.get('instructions') or '').strip()
    questions = data.get('questions')
    target_student_raw = data.get('target_student_id')
    target_student_id = None
    if target_student_raw is not None and str(target_student_raw).strip() != '':
        try:
            target_student_id = int(target_student_raw)
        except (ValueError, TypeError):
            target_student_id = None

    if target_student_id:
        target_student = db.session.get(User, target_student_id)
        if not target_student or target_student.role != 'student':
            return jsonify({'error': 'Selected target student does not exist.'}), 400
        if request.current_user.role == 'instructor':
            from backend.models.academic import is_instructor_authorized_for_student
            if not is_instructor_authorized_for_student(request.current_user.id, target_student_id):
                return jsonify({'error': 'Unauthorized: Selected student is not assigned to you.'}), 403

    # Validate questions for quizzes, exams, and assessments
    validated_questions = []
    if questions and isinstance(questions, list) and len(questions) > 0:
        for idx, q in enumerate(questions):
            q_num = idx + 1
            q_id = q.get('id') or q_num
            q_type = str(q.get('question_type') or 'mcq').lower().strip()
            q_text = (q.get('question') or q.get('text') or q.get('title') or '').strip()
            q_marks = float(q.get('marks') or (10.0 if q_type == 'programming' else (5.0 if q_type == 'descriptive' else (2.0 if q_type == 'short_answer' else 1.0))))

            if not q_text:
                return jsonify({'error': f'Question #{q_num} is missing question text.'}), 400

            if q_type == 'programming':
                problem_stmt = q.get('problem_statement') or q_text
                input_fmt = q.get('input_format') or 'Standard Input'
                output_fmt = q.get('output_format') or 'Standard Output'
                constraints = q.get('constraints') or ''
                supported_langs = q.get('supported_languages') or ['python', 'java', 'c', 'cpp']
                starter_code = q.get('starter_code') or {
                    'python': 'import sys\n\ndef solve():\n    pass\n\nif __name__ == "__main__":\n    solve()',
                    'cpp': '#include <iostream>\nusing namespace std;\n\nint main() {\n    return 0;\n}',
                    'c': '#include <stdio.h>\n\nint main() {\n    return 0;\n}',
                    'java': 'import java.util.Scanner;\n\npublic class Solution {\n    public static void main(String[] args) {\n    }\n}'
                }
                sample_cases = q.get('sample_test_cases') or []
                hidden_cases = q.get('hidden_test_cases') or []

                if not sample_cases and not hidden_cases:
                    return jsonify({'error': f'Programming question #{q_num} must contain at least one sample test case.'}), 400
                if not hidden_cases:
                    hidden_cases = [{'input': sc.get('input', ''), 'output': sc.get('output', '')} for sc in sample_cases]

                validated_questions.append({
                    'id': q_id,
                    'question_type': 'programming',
                    'question': q_text,
                    'problem_statement': problem_stmt,
                    'input_format': input_fmt,
                    'output_format': output_fmt,
                    'constraints': constraints,
                    'supported_languages': supported_langs,
                    'starter_code': starter_code,
                    'sample_test_cases': sample_cases,
                    'hidden_test_cases': hidden_cases,
                    'marks': q_marks,
                    'explanation': q.get('explanation') or ''
                })

            elif q_type == 'short_answer':
                acceptable = q.get('acceptable_answers') or [q.get('correct_answer') or q.get('sample_answer') or '']
                acceptable = [str(a).strip() for a in acceptable if str(a).strip()]
                keywords = [str(k).strip() for k in (q.get('keywords') or []) if str(k).strip()]
                sample_ans = (q.get('sample_answer') or (acceptable[0] if acceptable else '')).strip()

                if not acceptable and not sample_ans:
                    return jsonify({'error': f'Short answer question #{q_num} requires acceptable answers or a sample answer.'}), 400

                validated_questions.append({
                    'id': q_id,
                    'question_type': 'short_answer',
                    'question': q_text,
                    'acceptable_answers': acceptable,
                    'keywords': keywords,
                    'sample_answer': sample_ans,
                    'marks': q_marks,
                    'explanation': q.get('explanation') or ''
                })

            elif q_type == 'descriptive':
                sample_ans = (q.get('sample_answer') or q.get('rubric') or '').strip()
                key_points = [str(kp).strip() for kp in (q.get('key_points') or []) if str(kp).strip()]

                validated_questions.append({
                    'id': q_id,
                    'question_type': 'descriptive',
                    'question': q_text,
                    'sample_answer': sample_ans,
                    'key_points': key_points,
                    'marks': q_marks,
                    'explanation': q.get('explanation') or ''
                })

            else:
                # MCQ
                q_opts = q.get('options')
                if not q_opts or not isinstance(q_opts, list) or len(q_opts) < 2:
                    return jsonify({'error': f'Question #{q_num} must contain at least 2 options.'}), 400
                correct_opt = q.get('correct_option') if q.get('correct_option') is not None else (q.get('correct_answer') if q.get('correct_answer') is not None else q.get('answer'))
                if correct_opt is None or str(correct_opt).strip() == '':
                    return jsonify({'error': f'Question #{q_num} is missing a designated correct option.'}), 400

                validated_questions.append({
                    'id': q_id,
                    'question_type': 'mcq',
                    'question': q_text,
                    'options': [str(o).strip() for o in q_opts],
                    'correct_option': str(correct_opt).strip(),
                    'marks': q_marks,
                    'explanation': q.get('explanation') or ''
                })
    elif assessment_type in ['quiz', 'exam']:
        return jsonify({'error': 'Quizzes and examinations require at least one question.'}), 400

    questions_data = json.dumps(validated_questions) if validated_questions else None

    assessment = Assessment(
        subject_id=subject_id,
        topic_id=topic_id if topic_id else None,
        title=title,
        assessment_type=assessment_type,
        max_marks=max_marks,
        passing_marks=passing_marks,
        weightage=weightage,
        assessment_date=assessment_date,
        instructions=instructions if instructions else None,
        questions_data=questions_data,
        target_student_id=target_student_id,
        created_by=request.current_user.id
    )
    db.session.add(assessment)
    db.session.commit()

    # Deliver targeted academic notifications
    from backend.services.notification_service import create_notification
    if target_student_id:
        create_notification(
            user_id=target_student_id,
            title=f"New Assessment Assigned: {title}",
            message=f"Instructor {request.current_user.full_name} assigned a new {assessment_type} '{title}' in {subject.name}.",
            notification_type='academic',
            link_url='/student/progress'
        )
    elif subject.student_id:
        create_notification(
            user_id=subject.student_id,
            title=f"New Assessment Assigned: {title}",
            message=f"Instructor {request.current_user.full_name} assigned a new {assessment_type} '{title}' in {subject.name}.",
            notification_type='academic',
            link_url='/student/progress'
        )
    elif request.current_user.role == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids
        for st_id in get_instructor_assigned_student_ids(request.current_user.id):
            create_notification(
                user_id=st_id,
                title=f"New Course Assessment: {title}",
                message=f"Instructor {request.current_user.full_name} published a new {assessment_type} '{title}' in {subject.name}.",
                notification_type='academic',
                link_url='/student/progress'
            )

    return jsonify({'message': 'Assessment created successfully', 'assessment': assessment.to_dict()}), 201

@assessments_bp.route('/<int:assessment_id>/results', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def record_result(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404

    # Security check: Instructor can only record results for their own or assigned student's subject assessment
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
            return jsonify({'error': 'Unauthorized: You can only record grades for your authorized subjects.'}), 403

    data = request.get_json() or {}
    student_id = data.get('student_id')
    marks_obtained = data.get('marks_obtained')
    study_time_minutes = float(data.get('study_time_minutes', 60.0))
    attempt_count = int(data.get('attempt_count', 1))
    repeated_errors_count = int(data.get('repeated_errors_count', 0))
    completion_status = data.get('completion_status', 'completed')
    remarks = data.get('remarks', '').strip()

    if student_id is None or marks_obtained is None:
        return jsonify({'error': 'Student ID and marks obtained are required'}), 400

    marks_obtained = float(marks_obtained)
    if marks_obtained < 0 or marks_obtained > assessment.max_marks:
        return jsonify({'error': f'Marks obtained must be between 0 and {assessment.max_marks}'}), 400

    student = User.query.filter_by(id=student_id, role='student').first()
    if not student:
        return jsonify({'error': 'Student not found'}), 404

    percentage = (marks_obtained / assessment.max_marks) * 100.0

    # Upsert result
    existing = StudentAssessmentResult.query.filter_by(
        student_id=student_id,
        assessment_id=assessment_id
    ).first()

    allow_override = data.get('allow_override') is True or data.get('force') is True
    if existing and existing.completion_status == 'completed' and assessment.questions_data:
        # Protect auto-graded assessment submission from accidental overwrite
        if not allow_override and not remarks:
            return jsonify({
                'error': f'Student already has an auto-graded submission ({existing.marks_obtained}/{assessment.max_marks}). To record an authorized grade correction, please enter an explanation in remarks.',
                'requires_confirmation': True
            }), 409

    if existing:
        existing.marks_obtained = marks_obtained
        existing.percentage = percentage
        existing.study_time_minutes = study_time_minutes
        existing.attempt_count = attempt_count
        existing.repeated_errors_count = repeated_errors_count
        existing.completion_status = completion_status
        existing.remarks = remarks
        result = existing
    else:
        result = StudentAssessmentResult(
            student_id=student_id,
            assessment_id=assessment_id,
            marks_obtained=marks_obtained,
            percentage=percentage,
            study_time_minutes=study_time_minutes,
            attempt_count=attempt_count,
            repeated_errors_count=repeated_errors_count,
            completion_status=completion_status,
            remarks=remarks
        )
        db.session.add(result)

    db.session.commit()

    # Check and generate alerts if student is struggling
    AlertService.evaluate_and_generate_alerts(student_id, assessment.subject_id, request.current_user.id)

    return jsonify({'message': 'Result recorded successfully', 'result': result.to_dict()}), 200

@assessments_bp.route('/template.csv', methods=['GET'])
@token_required
@roles_required('instructor', 'admin')
def download_csv_template():
    """
    Returns an instructional CSV gradebook template for bulk imports with real enrolled student emails.
    """
    students_to_include = []
    if request.current_user.role == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids
        assigned_ids = get_instructor_assigned_student_ids(request.current_user.id)
        if assigned_ids:
            students_to_include = User.query.filter(User.role == 'student', User.id.in_(assigned_ids), User.is_active == True).all()
    else:
        students_to_include = User.query.filter_by(role='student', is_active=True).limit(20).all()

    lines = ["student_email,marks_obtained,study_time_minutes,attempt_count,repeated_errors_count,completion_status,remarks"]
    for s in students_to_include:
        lines.append(f"{s.email},,60,1,0,completed,")

    if len(lines) == 1:
        lines.append("# No assigned students enrolled yet. Enter student_email, marks_obtained, etc.")

    csv_content = "\n".join(lines) + "\n"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=gradebook_template.csv"}
    )

@assessments_bp.route('/<int:assessment_id>/import-results', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def import_results_csv(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404

    # Security check: Instructor can only import results for their authorized subjects
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
            return jsonify({'error': 'Unauthorized: You can only import grades for your authorized subjects.'}), 403

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded. Expected multipart form with key "file"'}), 400

    file = request.files['file']
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Uploaded file must be a .csv file'}), 400

    try:
        stream = io.StringIO(file.stream.read().decode('utf-8-sig'), newline=None)
        reader = csv.DictReader(stream)
    except Exception as e:
        return jsonify({'error': f'Failed to parse CSV: {str(e)}'}), 400

    success_count = 0
    errors = []
    row_num = 1

    for row in reader:
        row_num += 1
        identifier = row.get('student_email') or row.get('student_username') or row.get('student_id')
        marks_str = row.get('marks_obtained')

        if not identifier or marks_str is None:
            errors.append(f"Row {row_num}: Missing student identifier or marks_obtained")
            continue

        student = User.query.filter(
            (User.email == identifier.strip().lower()) |
            (User.username == identifier.strip()) |
            (User.id == identifier.strip() if identifier.strip().isdigit() else False)
        ).first()

        if not student:
            errors.append(f"Row {row_num}: Student '{identifier}' not found in system")
            continue

        try:
            marks = float(marks_str)
            if marks < 0 or marks > assessment.max_marks:
                errors.append(f"Row {row_num}: Marks {marks} out of range [0, {assessment.max_marks}] for student '{student.full_name}'")
                continue
        except ValueError:
            errors.append(f"Row {row_num}: Invalid numeric marks '{marks_str}'")
            continue

        study_time = float(row.get('study_time_minutes', 60.0) or 60.0)
        attempts = int(row.get('attempt_count', 1) or 1)
        errors_cnt = int(row.get('repeated_errors_count', 0) or 0)
        status = row.get('completion_status', 'completed') or 'completed'
        remarks = row.get('remarks', '')

        percentage = (marks / assessment.max_marks) * 100.0

        existing = StudentAssessmentResult.query.filter_by(
            student_id=student.id,
            assessment_id=assessment_id
        ).first()

        if existing and existing.completion_status == 'completed' and assessment.questions_data:
            errors.append(f"Row {row_num}: Student '{student.full_name}' already completed this auto-graded assessment. Manual CSV overwrite skipped to preserve genuine score.")
            continue

        if existing:
            existing.marks_obtained = marks
            existing.percentage = percentage
            existing.study_time_minutes = study_time
            existing.attempt_count = attempts
            existing.repeated_errors_count = errors_cnt
            existing.completion_status = status
            existing.remarks = remarks
        else:
            rec = StudentAssessmentResult(
                student_id=student.id,
                assessment_id=assessment_id,
                marks_obtained=marks,
                percentage=percentage,
                study_time_minutes=study_time,
                attempt_count=attempts,
                repeated_errors_count=errors_cnt,
                completion_status=status,
                remarks=remarks
            )
            db.session.add(rec)
        
        success_count += 1
        # Check alerts for imported student
        AlertService.evaluate_and_generate_alerts(student.id, assessment.subject_id, request.current_user.id)

    db.session.commit()

    return jsonify({
        'message': f'CSV import completed: {success_count} records imported/updated successfully.',
        'success_count': success_count,
        'rejected_count': len(errors),
        'errors': errors[:50]
    }), 200

@assessments_bp.route('/my-results', methods=['GET'])
@token_required
def get_my_results():
    results = StudentAssessmentResult.query.filter_by(
        student_id=request.current_user.id
    ).order_by(StudentAssessmentResult.created_at.desc()).all()
    return jsonify({'results': [r.to_dict() for r in results]}), 200

@assessments_bp.route('/student/<int:student_id>', methods=['GET'])
@token_required
def get_student_results(student_id):
    # Student can only view their own; instructor and admin can view any
    if request.current_user.role == 'student' and request.current_user.id != student_id:
        return jsonify({'error': 'Unauthorized to view other students records'}), 403

    query = StudentAssessmentResult.query.filter_by(student_id=student_id)

    # If instructor, check assignment or taught subjects
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_student
        if not is_instructor_authorized_for_student(request.current_user.id, student_id):
            taught_ids = [s.id for s in Subject.query.filter_by(instructor_id=request.current_user.id).all()]
            query = query.join(Assessment, StudentAssessmentResult.assessment_id == Assessment.id).filter(Assessment.subject_id.in_(taught_ids))

    results = query.order_by(StudentAssessmentResult.created_at.desc()).all()
    return jsonify({'results': [r.to_dict() for r in results]}), 200

@assessments_bp.route('/<int:assessment_id>/submit', methods=['POST'])
@token_required
def submit_assessment(assessment_id):
    user = request.current_user
    if user.role != 'student':
        return jsonify({'error': 'Only students can submit assessments.'}), 403

    assessment = db.session.get(Assessment, assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404

    target_st = getattr(assessment, 'target_student_id', None)
    if request.current_user.role == 'student' and target_st is not None and target_st != request.current_user.id:
        return jsonify({'error': 'Unauthorized: This assessment was not assigned to you.'}), 403

    data = request.get_json() or {}
    answers = data.get('answers') or {}
    study_time_minutes = float(data.get('study_time_minutes', 45.0) or 45.0)

    # Parse questions for objective and programming evaluation
    questions = []
    if assessment.questions_data:
        try:
            questions = json.loads(assessment.questions_data)
        except Exception:
            questions = []

    marks_obtained = 0.0
    errors_count = 0
    completion_status = 'completed'
    question_review = []
    is_pass = False

    def _is_answer_match(student_val, correct_val, q_options):
        if student_val is None or correct_val is None:
            return False
        s = str(student_val).strip()
        c = str(correct_val).strip()
        if not s or not c:
            return False
        if s.upper() == c.upper():
            return True
        letters = ['A', 'B', 'C', 'D', 'E', 'F']
        # If correct_val is letter ('A', 'B', etc.)
        if c.upper() in letters:
            c_idx = letters.index(c.upper())
            if c_idx < len(q_options):
                if s.upper() == str(q_options[c_idx]).strip().upper():
                    return True
            if s.upper().startswith(f"{c.upper()}:") or s.upper().startswith(f"OPTION {c.upper()}"):
                return True
        # If student_val is letter
        if s.upper() in letters:
            s_idx = letters.index(s.upper())
            if s_idx < len(q_options):
                if c.upper() == str(q_options[s_idx]).strip().upper():
                    return True
        # If correct_val is numeric index ('0', '1', etc.)
        if c.isdigit() and int(c) < len(letters):
            c_idx = int(c)
            if s.upper() == letters[c_idx]:
                return True
            if c_idx < len(q_options) and s.upper() == str(q_options[c_idx]).strip().upper():
                return True
        return False

    if questions:
        total_questions = len(questions)
        total_possible_marks = sum(float(q.get('marks', 1.0)) for q in questions)
        if total_possible_marks <= 0:
            total_possible_marks = assessment.max_marks

        earned_marks = 0.0
        has_descriptive = False

        for idx, q in enumerate(questions):
            qid = str(q.get('id') if q.get('id') is not None else idx)
            q_type = str(q.get('question_type') or 'mcq').lower().strip()
            q_marks = float(q.get('marks') or 1.0)
            raw_val = answers.get(qid) if qid in answers else answers.get(str(idx))

            if q_type == 'programming':
                student_lang = 'python'
                student_code = ''
                if isinstance(raw_val, dict):
                    student_lang = raw_val.get('language', 'python')
                    student_code = raw_val.get('code', '')
                elif isinstance(raw_val, str):
                    student_code = raw_val

                hidden_cases = q.get('hidden_test_cases') or q.get('sample_test_cases') or []
                eval_res = CodeExecutor.evaluate_test_cases(student_lang, student_code, hidden_cases, is_hidden=True)

                passed_ratio = (eval_res['passed'] / max(1, eval_res['total'])) if eval_res['total'] > 0 else 0.0
                q_earned = round(passed_ratio * q_marks, 2)
                earned_marks += q_earned
                is_correct = eval_res['all_passed']
                if not is_correct:
                    errors_count += 1

                question_review.append({
                    'id': qid,
                    'question_type': 'programming',
                    'question': q.get('question'),
                    'problem_statement': q.get('problem_statement'),
                    'student_code': student_code,
                    'language': student_lang,
                    'execution_status': eval_res['status'],
                    'test_cases_passed': eval_res['passed'],
                    'total_test_cases': eval_res['total'],
                    'marks_obtained': q_earned,
                    'max_marks': q_marks,
                    'is_correct': is_correct,
                    'test_case_results': eval_res['results'],
                    'sample_test_cases': q.get('sample_test_cases', []),
                    'explanation': q.get('explanation') or ''
                })

            elif q_type == 'short_answer':
                student_text = str(raw_val or '').strip()
                acceptable = q.get('acceptable_answers') or []
                keywords = q.get('keywords') or []
                sample_ans = q.get('sample_answer') or ''

                def _clean(s):
                    return re.sub(r'[^a-z0-9]', '', str(s).lower())

                clean_student = _clean(student_text)
                matched = False
                for acc in acceptable:
                    if clean_student and _clean(acc) == clean_student:
                        matched = True
                        break
                    if clean_student and len(clean_student) >= 4 and clean_student in _clean(acc):
                        matched = True
                        break

                matched_keywords = sum(1 for kw in keywords if _clean(kw) in clean_student)
                if matched:
                    score_fraction = 1.0
                elif keywords and len(keywords) > 0:
                    score_fraction = min(1.0, round(matched_keywords / len(keywords), 2))
                elif clean_student and _clean(sample_ans) in clean_student:
                    score_fraction = 1.0
                else:
                    score_fraction = 0.0

                q_earned = round(score_fraction * q_marks, 2)
                earned_marks += q_earned
                is_correct = score_fraction >= 0.5
                if not is_correct:
                    errors_count += 1

                question_review.append({
                    'id': qid,
                    'question_type': 'short_answer',
                    'question': q.get('question'),
                    'student_answer': student_text or 'No answer provided',
                    'sample_answer': sample_ans,
                    'acceptable_answers': acceptable,
                    'is_correct': is_correct,
                    'marks_obtained': q_earned,
                    'max_marks': q_marks,
                    'explanation': q.get('explanation') or f"Correct answer: {sample_ans}"
                })

            elif q_type == 'descriptive':
                has_descriptive = True
                student_text = str(raw_val or '').strip()
                sample_ans = q.get('sample_answer') or ''
                key_points = q.get('key_points') or []

                lower_student = student_text.lower()
                points_covered = []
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

                q_earned = round(score_fraction * q_marks, 2)
                earned_marks += q_earned
                is_correct = score_fraction >= 0.5

                question_review.append({
                    'id': qid,
                    'question_type': 'descriptive',
                    'question': q.get('question'),
                    'student_answer': student_text or 'No answer provided',
                    'sample_answer': sample_ans,
                    'key_points': key_points,
                    'key_points_covered': points_covered,
                    'is_correct': is_correct,
                    'marks_obtained': q_earned,
                    'max_marks': q_marks,
                    'needs_manual_grading': True,
                    'explanation': q.get('explanation') or sample_ans
                })

            else:
                # MCQ
                correct_ans = str(q.get('correct_option') or q.get('answer', '')).strip()
                student_ans = str(raw_val or '').strip()
                q_options = q.get('options') or []

                is_correct = _is_answer_match(student_ans, correct_ans, q_options)
                q_earned = q_marks if is_correct else 0.0
                earned_marks += q_earned
                if not is_correct:
                    errors_count += 1

                question_review.append({
                    'id': qid,
                    'question_type': 'mcq',
                    'question': q.get('question') or q.get('text'),
                    'student_answer': student_ans,
                    'correct_answer': correct_ans,
                    'is_correct': is_correct,
                    'marks_obtained': q_earned,
                    'max_marks': q_marks,
                    'explanation': q.get('explanation') or ''
                })

        if total_possible_marks > 0 and total_possible_marks != assessment.max_marks:
            marks_obtained = round((earned_marks / total_possible_marks) * assessment.max_marks, 2)
        else:
            marks_obtained = round(earned_marks, 2)

        percentage = round((marks_obtained / assessment.max_marks) * 100.0, 2)
        is_pass = marks_obtained >= assessment.passing_marks

        if has_descriptive:
            completion_status = 'pending_review'
            remarks = f"Submitted. Auto-graded sections: {marks_obtained}/{assessment.max_marks} marks. Written descriptive answers are pending instructor review."
        else:
            completion_status = 'completed'
            status_label = 'PASSED' if is_pass else 'NEEDS IMPROVEMENT'
            remarks = f"{status_label} — Auto-graded: {marks_obtained}/{assessment.max_marks} marks ({percentage}%)."
    else:
        completion_status = 'submitted'
        marks_obtained = 0.0
        percentage = 0.0
        remarks = "Assignment submitted. Pending instructor evaluation."

    existing = StudentAssessmentResult.query.filter_by(
        student_id=user.id,
        assessment_id=assessment_id
    ).first()

    now = datetime.utcnow()
    stored_answers_payload = {
        'answers': answers,
        'review': question_review,
        'is_pass': is_pass,
        'study_time_minutes': study_time_minutes
    }

    if existing:
        existing.attempt_count = (existing.attempt_count or 1) + 1
        existing.marks_obtained = marks_obtained
        existing.percentage = percentage
        existing.study_time_minutes = study_time_minutes
        existing.repeated_errors_count = errors_count
        existing.completion_status = completion_status
        existing.remarks = remarks
        existing.submission_answers = json.dumps(stored_answers_payload)
        existing.submission_date = now.date()
        result = existing
    else:
        result = StudentAssessmentResult(
            student_id=user.id,
            assessment_id=assessment_id,
            marks_obtained=marks_obtained,
            percentage=percentage,
            study_time_minutes=study_time_minutes,
            attempt_count=1,
            repeated_errors_count=errors_count,
            completion_status=completion_status,
            remarks=remarks,
            submission_answers=json.dumps(stored_answers_payload),
            submission_date=now.date()
        )
        db.session.add(result)

    db.session.commit()

    # Automatically generate alerts if struggling
    if completion_status == 'completed' and assessment.created_by:
        AlertService.evaluate_and_generate_alerts(user.id, assessment.subject_id, assessment.created_by)

    # Evaluate ML Difficulty Prediction & Recommendations if compatible features available
    auto_prediction = None
    if completion_status == 'completed' and assessment.topic_id:
        try:
            from backend.ml.predictor import MLPredictor
            from backend.models.ml_records import PredictionRecord
            from backend.services.recommendation_service import RecommendationService
            from backend.routes.predictions import compute_student_topic_features

            predictor = MLPredictor.get_instance()
            if predictor.is_ready():
                features, err_code = compute_student_topic_features(user.id, assessment.topic_id)
                if features and not err_code:
                    pred_res = predictor.predict(features)
                    if pred_res:
                        pred_record = PredictionRecord(
                            student_id=user.id,
                            topic_id=assessment.topic_id,
                            predicted_difficulty=pred_res['difficulty_category'],
                            confidence_score=float(pred_res.get('confidence', 0.85)),
                            features_data=json.dumps(features),
                            model_version=predictor.version_tag or 'v1.0.0-production-baseline',
                            created_at=now
                        )
                        db.session.add(pred_record)
                        db.session.commit()
                        RecommendationService.generate_for_prediction(pred_record)
                        auto_prediction = pred_record.to_dict()
        except Exception as pred_err:
            pass

    res_dict = result.to_dict()
    res_dict['review'] = question_review
    res_dict['is_pass'] = is_pass
    res_dict['auto_prediction'] = auto_prediction

    return jsonify({
        'message': f"Assessment submitted successfully. {remarks}",
        'result': res_dict
    }), 201

@assessments_bp.route('/student-available', methods=['GET'])
@token_required
def get_student_available_assessments():
    user = request.current_user
    if user.role != 'student':
        return jsonify({'error': 'Only students can view available assessments.'}), 403

    from backend.models.academic import get_student_assigned_instructor_ids
    assigned_inst_ids = get_student_assigned_instructor_ids(user.id)
    if assigned_inst_ids:
        subjects = Subject.query.filter(
            (Subject.student_id == user.id) |
            ((Subject.instructor_id.in_(assigned_inst_ids)) & (Subject.student_id == None)) |
            ((Subject.instructor_id == None) & (Subject.student_id == None))
        ).all()
    else:
        subjects = Subject.query.filter(
            (Subject.student_id == user.id) |
            ((Subject.instructor_id == None) & (Subject.student_id == None))
        ).all()

    subj_ids = [s.id for s in subjects]
    subject_id_filter = request.args.get('subject_id', type=int)
    topic_id_filter = request.args.get('topic_id', type=int)

    all_candidates = Assessment.query.order_by(Assessment.assessment_date.desc()).all()
    assessments = []
    for a in all_candidates:
        if subject_id_filter and a.subject_id != subject_id_filter:
            continue
        if topic_id_filter and a.topic_id != topic_id_filter:
            continue

        target_id = getattr(a, 'target_student_id', None)
        if target_id is not None:
            if target_id == user.id:
                assessments.append(a)
        else:
            if a.subject_id in subj_ids:
                assessments.append(a)

    submissions = {r.assessment_id: r for r in StudentAssessmentResult.query.filter_by(student_id=user.id).all()}

    output = []
    for a in assessments:
        ad = a.to_dict()
        sub = submissions.get(a.id)
        is_completed = sub and sub.completion_status == 'completed'
        
        # Security: Sanitize questions (never leak hidden test cases or unsubmitted answers)
        if ad.get('questions'):
            ad['questions'] = [sanitize_question_for_student(q, is_completed=is_completed) for q in ad['questions']]

        ad['my_submission'] = sub.to_dict() if sub else None
        ad['status'] = sub.completion_status if sub else 'not_started'
        output.append(ad)

    return jsonify({'assessments': output}), 200

@assessments_bp.route('/compiler-status', methods=['GET'])
@token_required
def get_compiler_environment():
    """Returns local compiler/runtime availability for student code execution."""
    return jsonify({'compilers': get_compiler_status()}), 200


@assessments_bp.route('/run-code', methods=['POST'])
@token_required
def run_assessment_code():
    """Runs student code against sample test cases or custom input during an assessment."""
    data = request.get_json() or {}
    assessment_id = data.get('assessment_id')
    question_id = data.get('question_id')
    language = data.get('language', 'python')
    code = data.get('code', '')
    custom_input = data.get('custom_input')

    if not code or not code.strip():
        return jsonify({'error': 'No code provided.'}), 400

    # Custom input execution
    if custom_input is not None and str(custom_input).strip() != '':
        exec_res = CodeExecutor.execute(language, code, stdin_input=str(custom_input))
        return jsonify({'type': 'custom', 'result': exec_res}), 200

    if not assessment_id or question_id is None:
        return jsonify({'error': 'assessment_id and question_id are required to run against sample test cases.'}), 400

    assessment = db.session.get(Assessment, int(assessment_id))
    if not assessment:
        return jsonify({'error': 'Assessment not found.'}), 404

    # Security check for student access
    if request.current_user.role == 'student':
        target_st = getattr(assessment, 'target_student_id', None)
        if target_st is not None and target_st != request.current_user.id:
            return jsonify({'error': 'Unauthorized: This assessment was not assigned to you.'}), 403

    questions = json.loads(assessment.questions_data) if assessment.questions_data else []
    target_q = None
    for q in questions:
        if str(q.get('id')) == str(question_id):
            target_q = q
            break

    if not target_q:
        return jsonify({'error': 'Question not found in assessment.'}), 404

    sample_cases = target_q.get('sample_test_cases') or []
    if not sample_cases:
        # Run default
        exec_res = CodeExecutor.execute(language, code, stdin_input="")
        return jsonify({'type': 'custom', 'result': exec_res}), 200

    # Evaluate against visible sample test cases
    test_res = CodeExecutor.evaluate_test_cases(language, code, sample_cases, is_hidden=False)
    return jsonify({'type': 'sample_test_cases', 'result': test_res}), 200


@assessments_bp.route('/practice-quiz/run-code', methods=['POST'])
@token_required
def run_practice_code():
    """Runs student code against sample test cases or custom input during AI Practice Quiz."""
    data = request.get_json() or {}
    session_id = data.get('session_id')
    question_id = data.get('question_id')
    language = data.get('language', 'python')
    code = data.get('code', '')
    custom_input = data.get('custom_input')

    if not code or not code.strip():
        return jsonify({'error': 'No code provided.'}), 400

    # Custom input execution
    if custom_input is not None and str(custom_input).strip() != '':
        exec_res = CodeExecutor.execute(language, code, stdin_input=str(custom_input))
        return jsonify({'type': 'custom', 'result': exec_res}), 200

    if not session_id or question_id is None:
        return jsonify({'error': 'session_id and question_id are required to run against sample test cases.'}), 400

    from backend.models.academic import PracticeQuizSession
    session = PracticeQuizSession.query.filter_by(session_id=str(session_id)).first()
    if not session:
        return jsonify({'error': 'Practice quiz session not found.'}), 404

    questions = json.loads(session.questions_data) if session.questions_data else []
    target_q = None
    for q in questions:
        if str(q.get('id')) == str(question_id):
            target_q = q
            break

    if not target_q:
        return jsonify({'error': 'Question not found in quiz session.'}), 404

    sample_cases = target_q.get('sample_test_cases') or []
    if not sample_cases:
        exec_res = CodeExecutor.execute(language, code, stdin_input="")
        return jsonify({'type': 'custom', 'result': exec_res}), 200

    test_res = CodeExecutor.evaluate_test_cases(language, code, sample_cases, is_hidden=False)
    return jsonify({'type': 'sample_test_cases', 'result': test_res}), 200


@assessments_bp.route('/practice-quiz', methods=['POST'])
@token_required
def get_practice_quiz():
    """Generate a Gemini-powered formative practice quiz supporting MCQ, Short Answer, Descriptive, and Coding."""
    data = request.get_json() or {}
    topic_id = data.get('topic_id')
    subject_id = data.get('subject_id')
    difficulty = data.get('difficulty', 'Medium')
    question_count = data.get('question_count', 5)
    question_type = data.get('question_type', 'mixed')

    if not topic_id:
        return jsonify({
            'error': 'topic_id is required for practice quiz generation',
            'category': 'VALIDATION_ERROR'
        }), 400

    from backend.services.quiz_service import generate_ai_practice_quiz, GeminiQuizError
    try:
        quiz_data = generate_ai_practice_quiz(
            topic_id=int(topic_id),
            subject_id=int(subject_id) if subject_id else None,
            difficulty=difficulty,
            question_count=question_count,
            student_id=request.current_user.id,
            question_type=question_type
        )
        return jsonify(quiz_data), 200
    except GeminiQuizError as g_err:
        return jsonify(g_err.to_dict()), g_err.status_code
    except Exception as exc:
        import logging
        logging.getLogger(__name__).error(f"Unexpected error in practice quiz generation: {exc}")
        return jsonify({
            'error': 'An unexpected error occurred while communicating with Google Gemini.',
            'category': 'INTERNAL_ERROR',
            'ai_service': 'Google Gemini'
        }), 500


@assessments_bp.route('/practice-quiz/submit', methods=['POST'])
@token_required
def submit_practice_quiz():
    """Grade a completed practice quiz, record attempt in MongoDB, and return explanations."""
    user = request.current_user
    data = request.get_json() or {}
    session_id = data.get('session_id')
    answers = data.get('answers') or {}
    study_time_minutes = float(data.get('study_time_minutes', 15.0) or 15.0)

    from backend.services.quiz_service import grade_ai_practice_quiz, GeminiQuizError

    if session_id:
        try:
            result = grade_ai_practice_quiz(
                session_id=session_id,
                answers=answers,
                student_id=user.id,
                study_time_minutes=study_time_minutes
            )
            return jsonify(result), 200
        except GeminiQuizError as g_err:
            return jsonify(g_err.to_dict()), g_err.status_code
        except Exception as exc:
            import logging
            logging.getLogger(__name__).error(f"Error grading practice quiz session: {exc}")
            return jsonify({'error': 'Failed to evaluate practice quiz answers.', 'category': 'GRADING_ERROR'}), 500

    return jsonify({
        'error': 'Missing session_id. Please start an active AI practice quiz session before submitting.',
        'category': 'INVALID_SESSION'
    }), 400


@assessments_bp.route('/practice-quiz/history', methods=['GET'])
@token_required
def get_practice_quiz_history():
    """Return student's past AI practice quiz attempts."""
    user = request.current_user
    topic_id = request.args.get('topic_id', type=int)
    subject_id = request.args.get('subject_id', type=int)

    from backend.models.academic import PracticeQuizAttempt
    query = PracticeQuizAttempt.query.filter_by(student_id=user.id)
    if topic_id:
        query = query.filter_by(topic_id=topic_id)
    if subject_id:
        query = query.filter_by(subject_id=subject_id)

    attempts = query.order_by(PracticeQuizAttempt.created_at.desc()).limit(20).all()
    return jsonify({'attempts': [a.to_dict() for a in attempts]}), 200


@assessments_bp.route('/results/<int:result_id>', methods=['PUT'])
@assessments_bp.route('/results/<int:result_id>/grade', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def grade_submission(result_id):
    """Allows instructors to manually evaluate descriptive questions, update question scores, and finalize grades."""
    result = db.session.get(StudentAssessmentResult, result_id)
    if not result:
        return jsonify({'error': 'Submission result not found'}), 404

    assessment = result.assessment
    if request.current_user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(request.current_user.id, assessment.subject):
            return jsonify({'error': 'Unauthorized to grade submissions for another instructor\'s assessment.'}), 403

    data = request.get_json() or {}
    question_scores = data.get('question_scores') or {}
    remarks = data.get('remarks', '').strip()
    marks_override = data.get('marks_obtained')

    # Load stored submission answers payload
    stored_payload = {}
    if result.submission_answers:
        try:
            stored_payload = json.loads(result.submission_answers) if isinstance(result.submission_answers, str) else result.submission_answers
        except Exception:
            stored_payload = {}

    reviews = stored_payload.get('review') or []
    if question_scores and reviews:
        updated_earned = 0.0
        for item in reviews:
            qid_str = str(item.get('id'))
            if qid_str in question_scores:
                try:
                    new_score = float(question_scores[qid_str])
                    max_q = float(item.get('max_marks', 1.0))
                    new_score = max(0.0, min(max_q, new_score))
                    item['marks_obtained'] = new_score
                    item['is_correct'] = (new_score >= (max_q * 0.5))
                    item['instructor_graded'] = True
                except (ValueError, TypeError):
                    pass
            updated_earned += float(item.get('marks_obtained', 0.0))

        total_q_max = sum(float(it.get('max_marks', 1.0)) for it in reviews)
        if total_q_max > 0:
            final_marks = round((updated_earned / total_q_max) * assessment.max_marks, 2)
        else:
            final_marks = round(updated_earned, 2)
    elif marks_override is not None:
        final_marks = float(marks_override)
    else:
        final_marks = float(result.marks_obtained or 0.0)

    final_marks = max(0.0, min(assessment.max_marks, final_marks))
    percentage = round((final_marks / assessment.max_marks) * 100.0, 2)

    result.marks_obtained = final_marks
    result.percentage = percentage
    result.completion_status = 'completed'
    if remarks:
        result.remarks = remarks
    else:
        result.remarks = f"Graded by Instructor {request.current_user.full_name}: {final_marks}/{assessment.max_marks} marks ({percentage}%)."

    stored_payload['review'] = reviews
    result.submission_answers = json.dumps(stored_payload)

    db.session.commit()

    # Notify student
    from backend.services.notification_service import create_notification
    create_notification(
        user_id=result.student_id,
        title=f"Assessment Graded: {assessment.title}",
        message=f"Instructor {request.current_user.full_name} has finalized your grade for '{assessment.title}'. Score: {final_marks}/{assessment.max_marks} ({percentage}%).",
        notification_type='academic',
        link_url='/student/progress'
    )

    # Evaluate alerts
    AlertService.evaluate_and_generate_alerts(result.student_id, assessment.subject_id, request.current_user.id)

    return jsonify({'message': 'Submission graded successfully', 'result': result.to_dict()}), 200
