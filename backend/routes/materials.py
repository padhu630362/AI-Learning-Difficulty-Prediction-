import os
import json
import uuid
from flask import Blueprint, request, jsonify, current_app, send_file
from werkzeug.utils import secure_filename

from backend.extensions import db
from backend.models.academic import Topic, TopicMaterial, Subject
from backend.services.content_analyzer import analyze_document_content
from backend.utils.decorators import token_required, roles_required

materials_bp = Blueprint('materials', __name__)

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'csv', 'xlsx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@materials_bp.route('/topics', methods=['GET'])
@token_required
def list_all_topics():
    """List topics across all subjects or filtered by subject_id."""
    subject_id = request.args.get('subject_id', type=int)
    query = Topic.query

    if subject_id:
        query = query.filter_by(subject_id=subject_id)

    topics = query.order_by(Topic.order_index.asc()).all()

    result = []
    for t in topics:
        d = t.to_dict()
        d['materials_count'] = len(t.materials)
        result.append(d)

    return jsonify({'topics': result}), 200


@materials_bp.route('/topics/<int:topic_id>/materials', methods=['GET'])
@token_required
def get_topic_materials(topic_id):
    """Retrieve all learning materials and their content analysis for a specific topic."""
    topic = db.session.get(Topic, topic_id)
    if not topic:
        return jsonify({'error': 'Topic not found'}), 404

    materials = TopicMaterial.query.filter_by(topic_id=topic_id).order_by(TopicMaterial.created_at.desc()).all()
    return jsonify({
        'topic': {
            'id': topic.id,
            'name': topic.name,
            'subject_id': topic.subject_id,
            'subject_name': topic.subject.name if topic.subject else None
        },
        'materials': [m.to_dict() for m in materials]
    }), 200


@materials_bp.route('/topics/<int:topic_id>/materials', methods=['POST'])
@token_required
def upload_topic_material(topic_id):
    """
    Upload and analyze a learning material document (TXT, PDF, DOCX) for a topic.
    Extracts text, computes readability metrics, extracts key concepts,
    builds an extractive summary, and generates study recommendations.
    """
    # Consume incoming multipart stream first to prevent ungraceful socket reset (ERR_CONNECTION_RESET)
    if 'file' not in request.files:
        return jsonify({'error': 'No file part provided in the request.'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected for upload.'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file format. Supported file formats: .pdf, .docx, .txt, .csv, .xlsx'}), 400

    topic = db.session.get(Topic, topic_id)
    if not topic:
        return jsonify({'error': f'Topic with ID {topic_id} was not found.'}), 404

    # Permission check: Instructors can upload to their subjects; students can upload study notes
    user = request.current_user
    if user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if topic.subject and not is_instructor_authorized_for_subject(user.id, topic.subject):
            return jsonify({'error': 'You can only upload materials to subjects you instruct.'}), 403

    # Ensure uploads directory exists
    materials_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'materials')
    os.makedirs(materials_dir, exist_ok=True)

    original_filename = secure_filename(file.filename) or 'document'
    file_ext = original_filename.rsplit('.', 1)[1].lower()

    # Generate unique safe filename
    unique_filename = f"{uuid.uuid4().hex[:12]}_{original_filename}"
    file_path = os.path.join(materials_dir, unique_filename)

    # Save to disk
    file.save(file_path)
    file_size = os.path.getsize(file_path)

    # Check file size limit (16MB)
    max_bytes = current_app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024)
    if file_size > max_bytes:
        os.remove(file_path)
        return jsonify({'error': f'File exceeds maximum permitted size of {max_bytes // (1024 * 1024)} MB.'}), 400

    # Execute Content Analysis
    try:
        analysis = analyze_document_content(file_path, file_ext)
    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': f'Document analysis failed: {str(exc)}'}), 422

    # Save record to database
    material = TopicMaterial(
        topic_id=topic_id,
        user_id=user.id,
        filename=unique_filename,
        original_filename=original_filename,
        file_type=file_ext,
        file_size_bytes=file_size,
        file_path=file_path,
        word_count=analysis['word_count'],
        reading_time_minutes=analysis['reading_time_minutes'],
        readability_score=analysis['readability_score'],
        estimated_difficulty=analysis['estimated_difficulty'],
        summary=analysis['summary'],
        key_concepts=json.dumps(analysis['key_concepts']),
        study_recommendations=json.dumps(analysis['study_recommendations']),
        extracted_text_preview=analysis['extracted_text_preview']
    )

    db.session.add(material)
    db.session.commit()

    return jsonify({
        'message': f"'{original_filename}' successfully uploaded and analyzed.",
        'material': material.to_dict(),
        'analysis': analysis
    }), 201


@materials_bp.route('/materials/upload', methods=['POST'])
@materials_bp.route('/upload', methods=['POST'])
@token_required
def upload_general_material():
    """
    General learning material upload endpoint supporting PDF, DOCX, TXT, CSV, XLSX.
    Accepts subject_id and optional topic_id.
    """
    user = request.current_user
    subject_id = request.form.get('subject_id', type=int)
    topic_id = request.form.get('topic_id', type=int)

    if not subject_id:
        return jsonify({'error': 'subject_id is required'}), 400

    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    # Permission check
    if user.role == 'student':
        if subject.student_id and subject.student_id != user.id:
            return jsonify({'error': 'Unauthorized to upload materials to another student\'s subject.'}), 403
    elif user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(user.id, subject):
            return jsonify({'error': 'You can only upload materials to subjects you instruct.'}), 403

    # Resolve or create topic
    topic = None
    if topic_id:
        topic = db.session.get(Topic, topic_id)
        if not topic or topic.subject_id != subject.id:
            return jsonify({'error': 'Specified topic does not belong to this subject.'}), 404
    else:
        # Fall back to first topic or create a default General Topics module
        topic = Topic.query.filter_by(subject_id=subject.id).order_by(Topic.order_index.asc()).first()
        if not topic:
            topic = Topic(
                subject_id=subject.id,
                name="Core Learning Materials",
                description=f"Primary course modules and reference texts for {subject.name}",
                difficulty_level="intermediate",
                order_index=1
            )
            db.session.add(topic)
            db.session.flush()

    if 'file' not in request.files:
        return jsonify({'error': 'No file part provided in request.'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected for upload.'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file format. Supported file formats: .pdf, .docx, .txt, .csv, .xlsx'}), 400

    materials_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'materials')
    os.makedirs(materials_dir, exist_ok=True)

    original_filename = secure_filename(file.filename) or 'learning_material'
    file_ext = original_filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex[:12]}_{original_filename}"
    file_path = os.path.join(materials_dir, unique_filename)

    file.save(file_path)
    file_size = os.path.getsize(file_path)

    max_bytes = current_app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024)
    if file_size > max_bytes:
        os.remove(file_path)
        return jsonify({'error': f'File exceeds maximum permitted size of {max_bytes // (1024 * 1024)} MB.'}), 400

    try:
        analysis = analyze_document_content(file_path, file_ext)
    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': f'Document analysis failed: {str(exc)}'}), 422

    material = TopicMaterial(
        topic_id=topic.id,
        user_id=user.id,
        filename=unique_filename,
        original_filename=original_filename,
        file_type=file_ext,
        file_size_bytes=file_size,
        file_path=file_path,
        word_count=analysis['word_count'],
        reading_time_minutes=analysis['reading_time_minutes'],
        readability_score=analysis['readability_score'],
        estimated_difficulty=analysis['estimated_difficulty'],
        summary=analysis['summary'],
        key_concepts=json.dumps(analysis['key_concepts']),
        study_recommendations=json.dumps(analysis['study_recommendations']),
        extracted_text_preview=analysis['extracted_text_preview']
    )
    db.session.add(material)
    db.session.commit()

    return jsonify({
        'message': f"'{original_filename}' successfully uploaded and analyzed.",
        'material': material.to_dict(),
        'analysis': analysis
    }), 201


@materials_bp.route('/materials/<int:material_id>', methods=['GET'])
@token_required
def get_material_detail(material_id):
    """Retrieve full metadata and content analysis for a single material."""
    material = db.session.get(TopicMaterial, material_id)
    if not material:
        return jsonify({'error': 'Material not found'}), 404

    return jsonify({'material': material.to_dict()}), 200


@materials_bp.route('/materials/<int:material_id>/download', methods=['GET'])
@token_required
def download_material(material_id):
    """Securely download an uploaded learning material."""
    material = db.session.get(TopicMaterial, material_id)
    if not material:
        return jsonify({'error': 'Material not found'}), 404

    user = request.current_user
    if user.role == 'student':
        if material.topic and material.topic.subject and material.topic.subject.student_id:
            if material.topic.subject.student_id != user.id:
                return jsonify({'error': 'Access denied to this learning material.'}), 403
    elif user.role == 'instructor':
        from backend.models.academic import is_instructor_authorized_for_subject
        if material.topic and material.topic.subject and not is_instructor_authorized_for_subject(user.id, material.topic.subject):
            return jsonify({'error': 'Access denied to this learning material.'}), 403

    if not os.path.exists(material.file_path):
        return jsonify({'error': 'File not found on server storage.'}), 404

    return send_file(
        material.file_path,
        as_attachment=True,
        download_name=material.original_filename
    )


@materials_bp.route('/materials/<int:material_id>', methods=['DELETE'])
@token_required
def delete_material(material_id):
    """Delete an uploaded learning material and its associated analysis."""
    material = db.session.get(TopicMaterial, material_id)
    if not material:
        return jsonify({'error': 'Material not found'}), 404

    user = request.current_user
    is_owner = material.user_id == user.id
    from backend.models.academic import is_instructor_authorized_for_subject
    is_instructor = user.role == 'instructor' and material.topic.subject and is_instructor_authorized_for_subject(user.id, material.topic.subject)
    is_admin = user.role == 'admin'

    if not (is_owner or is_instructor or is_admin):
        return jsonify({'error': 'You do not have permission to delete this material.'}), 403

    # Remove physical file
    if os.path.exists(material.file_path):
        try:
            os.remove(material.file_path)
        except Exception:
            pass

    db.session.delete(material)
    db.session.commit()

    return jsonify({'message': f"Material '{material.original_filename}' deleted successfully."}), 200

