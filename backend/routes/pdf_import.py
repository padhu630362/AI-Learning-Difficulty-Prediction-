"""
EduPredict AI — Smart PDF Curriculum & Topic Import Blueprint
Allows instructors to:
1. Upload syllabus/textbook/material PDFs and intelligently extract subjects, chapters, and topics.
2. Review and edit extracted curriculum before saving, with duplicate warnings & append-to-existing options.
3. Generate grounded, difficult MCQs directly from the uploaded document material.
4. Publish reviewed questions as formal assessments connected to the approved topics.
"""

import os
import re
import json
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from backend.extensions import db
from backend.models.academic import Subject, Topic, Assessment
from backend.utils.decorators import token_required, roles_required
from backend.routes.subjects import normalize_academic_name
from backend.services.pdf_curriculum_service import (
    extract_curriculum_from_pdf,
    extract_text_from_pdf,
    generate_grounded_mcqs
)

pdf_import_bp = Blueprint('pdf_import', __name__)

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@pdf_import_bp.route('/upload-and-extract', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def upload_and_extract_curriculum():
    """
    Upload an educational PDF (syllabus, notes, textbook) and extract
    structured subject name, code, description, and list of topics.
    Also performs duplicate check against instructor's existing subjects.
    """
    user = request.current_user

    if 'file' not in request.files:
        return jsonify({'error': 'No file part found in upload request.'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected for upload.'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file format. Only educational .pdf documents are supported.'}), 400

    original_filename = secure_filename(file.filename) or 'syllabus.pdf'

    # Ensure upload directory exists
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'curriculum_pdfs')
    os.makedirs(upload_dir, exist_ok=True)

    unique_filename = f"{uuid.uuid4().hex[:12]}_{original_filename}"
    file_path = os.path.join(upload_dir, unique_filename)

    file.save(file_path)
    file_size = os.path.getsize(file_path)

    # Validate file size (16MB limit)
    max_bytes = current_app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024)
    if file_size > max_bytes:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': f'PDF file exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB.'}), 400

    # Extract curriculum
    try:
        curriculum = extract_curriculum_from_pdf(file_path, original_filename)
    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': f'Failed to process PDF curriculum: {str(exc)}'}), 422

    # Check for duplicates among instructor's subjects
    extracted_subject_name = curriculum.get('subject_name', '').strip()
    extracted_subject_code = curriculum.get('subject_code', '').strip().upper()
    norm_name = normalize_academic_name(extracted_subject_name)

    existing_subjects = Subject.query.filter_by(instructor_id=user.id).all()
    matching_subject = None

    for s in existing_subjects:
        if normalize_academic_name(s.name) == norm_name or (s.code and s.code.upper() == extracted_subject_code):
            matching_subject = s
            break

    conflicting_topics = []
    if matching_subject:
        existing_topic_names = {normalize_academic_name(t.name) for t in matching_subject.topics}
        for t in curriculum.get('topics', []):
            if normalize_academic_name(t.get('name', '')) in existing_topic_names:
                conflicting_topics.append(t.get('name'))

    duplicate_check = {
        'has_matching_subject': matching_subject is not None,
        'matching_subject': {
            'id': matching_subject.id,
            'name': matching_subject.name,
            'code': matching_subject.code,
            'topic_count': len(matching_subject.topics)
        } if matching_subject else None,
        'conflicting_topics': conflicting_topics,
        'suggested_action': 'append' if matching_subject else 'create_new'
    }

    # Store file_path in curriculum response for question generation
    curriculum['file_path'] = file_path
    curriculum['original_filename'] = original_filename
    curriculum['file_size_bytes'] = file_size

    return jsonify({
        'message': f"Curriculum extracted successfully from '{original_filename}'.",
        'curriculum': curriculum,
        'duplicate_check': duplicate_check
    }), 200


@pdf_import_bp.route('/commit', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def commit_curriculum():
    """
    Save approved curriculum into the database.
    Supports either:
    - Creating a brand new Subject with topics.
    - Appending new topics to an existing Subject without duplicating existing topics.
    """
    user = request.current_user
    data = request.get_json() or {}

    mode = data.get('mode', 'create_new')  # 'create_new' or 'append_to_existing'
    existing_subject_id = data.get('existing_subject_id')
    topics_data = data.get('topics', [])

    if not topics_data or len(topics_data) == 0:
        return jsonify({'error': 'Please select at least one topic to import.'}), 400

    target_subject = None

    if mode == 'append_to_existing':
        if not existing_subject_id:
            return jsonify({'error': 'Existing Subject ID is required for append mode.'}), 400
        target_subject = db.session.get(Subject, int(existing_subject_id))
        if not target_subject:
            return jsonify({'error': 'Selected target subject was not found.'}), 404
        if user.role == 'instructor' and target_subject.instructor_id != user.id:
            return jsonify({'error': 'Unauthorized: You can only append topics to your own subjects.'}), 403

    else:
        # Create new subject
        name = (data.get('subject_name') or '').strip()
        code = (data.get('subject_code') or '').strip().upper()
        description = (data.get('description') or '').strip()
        academic_term = (data.get('academic_term') or '').strip()

        if not name:
            return jsonify({'error': 'Subject name is required.'}), 400

        # Duplicate check against instructor's existing subjects
        norm_name = normalize_academic_name(name)
        existing_subjects = Subject.query.filter_by(instructor_id=user.id).all()
        for s in existing_subjects:
            if normalize_academic_name(s.name) == norm_name:
                return jsonify({
                    'error': f"You already have a subject named '{s.name}'. You can either rename it or choose 'Append to existing subject'.",
                    'existing_subject_id': s.id
                }), 409

        # Ensure code is unique if provided
        if not code:
            words = re.findall(r'[A-Za-z]+', name)
            initials = "".join(w[0].upper() for w in words[:4])
            code = f"{initials}101"

        existing_code = Subject.query.filter_by(code=code).first()
        if existing_code:
            code = f"{code}-{user.id}"

        target_subject = Subject(
            name=name,
            code=code,
            description=description,
            academic_term=academic_term if academic_term else None,
            instructor_id=user.id,
            student_id=None
        )
        db.session.add(target_subject)
        db.session.flush()

    # Add approved topics
    existing_topic_norms = {normalize_academic_name(t.name) for t in target_subject.topics}
    current_max_order = max([t.order_index or 1 for t in target_subject.topics], default=0)

    added_topics = []
    skipped_topics = []

    for idx, t_info in enumerate(topics_data):
        t_name = (t_info.get('name') or '').strip()
        if not t_name:
            continue

        t_norm = normalize_academic_name(t_name)
        if t_norm in existing_topic_norms:
            skipped_topics.append(t_name)
            continue

        desc = (t_info.get('description') or '').strip()
        learning_objs = t_info.get('learning_objectives', '')
        if isinstance(learning_objs, list):
            learning_objs = " • " + "\n • ".join(learning_objs)
        elif not isinstance(learning_objs, str):
            learning_objs = str(learning_objs)

        diff = (t_info.get('difficulty_level') or 'intermediate').strip().lower()
        if diff not in ['easy', 'intermediate', 'advanced']:
            diff = 'intermediate'

        order = current_max_order + idx + 1

        topic = Topic(
            subject_id=target_subject.id,
            name=t_name,
            description=desc,
            learning_objectives=learning_objs,
            difficulty_level=diff,
            order_index=order
        )
        db.session.add(topic)
        added_topics.append(t_name)
        existing_topic_norms.add(t_norm)

    db.session.commit()

    return jsonify({
        'message': f"Curriculum saved successfully! Added {len(added_topics)} topic(s) to '{target_subject.name}'.",
        'subject': target_subject.to_dict(current_user=user),
        'added_topics': added_topics,
        'skipped_topics': skipped_topics,
        'topics_count': len(target_subject.topics)
    }), 201


@pdf_import_bp.route('/generate-questions', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def generate_questions_from_pdf():
    """
    Generate multiple-choice questions grounded in the uploaded PDF for a selected topic.
    """
    data = request.get_json() or {}
    file_path = data.get('file_path')
    topic_name = (data.get('topic_name') or '').strip()
    difficulty = data.get('difficulty', 'Medium')
    count = int(data.get('count', 5))

    if not topic_name:
        return jsonify({'error': 'Topic name is required for question generation.'}), 400

    if not file_path or not os.path.isfile(file_path):
        return jsonify({'error': 'Source PDF document was not found or has expired. Please re-upload the document.'}), 404

    try:
        raw_text, _, _ = extract_text_from_pdf(file_path)
    except Exception as exc:
        return jsonify({'error': f'Failed to read source PDF: {str(exc)}'}), 422

    try:
        questions = generate_grounded_mcqs(raw_text, topic_name, difficulty, count)
        return jsonify({
            'topic_name': topic_name,
            'difficulty': difficulty,
            'questions': questions
        }), 200
    except Exception as exc:
        return jsonify({'error': f'Question generation failed: {str(exc)}'}), 500


@pdf_import_bp.route('/publish-assessment', methods=['POST'])
@token_required
@roles_required('instructor', 'admin')
def publish_pdf_assessment():
    """
    Publish reviewed and approved MCQs as an official Assessment linked to the subject and topic.
    Immediately accessible by assigned students.
    """
    user = request.current_user
    data = request.get_json() or {}

    subject_id = data.get('subject_id')
    topic_id = data.get('topic_id')
    title = (data.get('title') or '').strip()
    assessment_type = (data.get('assessment_type') or 'quiz').strip().lower()
    max_marks = float(data.get('max_marks', 100.0) or 100.0)
    passing_marks = float(data.get('passing_marks', 40.0) or 40.0)
    assessment_date_str = data.get('assessment_date') or datetime.utcnow().strftime('%Y-%m-%d')
    questions = data.get('questions', [])
    target_student_id = data.get('target_student_id')

    if not subject_id or not title:
        return jsonify({'error': 'Subject ID and Assessment title are required.'}), 400

    if not questions or len(questions) == 0:
        return jsonify({'error': 'Assessment must contain at least one question.'}), 400

    subject = db.session.get(Subject, int(subject_id))
    if not subject:
        return jsonify({'error': 'Specified subject was not found.'}), 404

    if user.role == 'instructor' and subject.instructor_id != user.id:
        return jsonify({'error': 'Unauthorized: You can only publish assessments for subjects you instruct.'}), 403

    if topic_id:
        topic = db.session.get(Topic, int(topic_id))
        if not topic or topic.subject_id != subject.id:
            return jsonify({'error': 'Specified topic does not belong to the selected subject.'}), 400

    try:
        assessment_date = datetime.strptime(assessment_date_str, '%Y-%m-%d').date()
    except ValueError:
        assessment_date = datetime.utcnow().date()

    # Format questions cleanly
    sanitized_questions = []
    for idx, q in enumerate(questions):
        sanitized_questions.append({
            'id': idx + 1,
            'question': q.get('question', '').strip(),
            'options': [str(opt).strip() for opt in q.get('options', [])[:4]],
            'correct_option': str(q.get('correct_option', 'A')).strip().upper(),
            'explanation': str(q.get('explanation', '')).strip()
        })

    assessment = Assessment(
        subject_id=subject.id,
        topic_id=int(topic_id) if topic_id else None,
        title=title,
        assessment_type=assessment_type,
        max_marks=max_marks,
        passing_marks=passing_marks,
        weightage=1.0,
        assessment_date=assessment_date,
        instructions=f"Diagnostic practice assessment generated from curriculum study material for {subject.name}.",
        questions_data=json.dumps(sanitized_questions),
        target_student_id=int(target_student_id) if target_student_id else None,
        created_by=user.id
    )

    db.session.add(assessment)
    db.session.commit()

    return jsonify({
        'message': f"Assessment '{title}' successfully published with {len(sanitized_questions)} questions!",
        'assessment': assessment.to_dict()
    }), 201

