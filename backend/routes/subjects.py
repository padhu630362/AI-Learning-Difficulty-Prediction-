import re
import unicodedata
from flask import Blueprint, request, jsonify
from backend.extensions import db
from backend.models.academic import Subject, Topic
from backend.utils.decorators import token_required

subjects_bp = Blueprint('subjects', __name__)

def normalize_academic_name(text):
    if not text:
        return ""
    norm = unicodedata.normalize('NFKC', str(text))
    return re.sub(r'\s+', ' ', norm).strip().lower()

@subjects_bp.route('', methods=['GET'])
@token_required
def get_subjects():
    user = request.current_user
    only_mine = request.args.get('only_mine') == 'true'
    student_id_filter = request.args.get('student_id', type=int)
    include_topics = request.args.get('include_topics') == 'true'

    if user.role == 'student':
        from backend.models.academic import get_student_assigned_instructor_ids
        assigned_inst_ids = get_student_assigned_instructor_ids(user.id)
        if only_mine or not assigned_inst_ids:
            subjects = Subject.query.filter_by(student_id=user.id).order_by(Subject.name.asc()).all()
        else:
            # Students see their own created subjects + curriculum subjects explicitly taught by assigned mentors
            subjects = Subject.query.filter(
                (Subject.student_id == user.id) |
                ((Subject.instructor_id.in_(assigned_inst_ids)) & (Subject.student_id == None))
            ).order_by(Subject.name.asc()).all()
    elif user.role == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids, is_instructor_authorized_for_student
        assigned_student_ids = get_instructor_assigned_student_ids(user.id)
        if student_id_filter:
            if not is_instructor_authorized_for_student(user.id, student_id_filter):
                return jsonify({'error': 'Unauthorized: Student is not assigned to you.'}), 403
            subjects = Subject.query.filter_by(student_id=student_id_filter).order_by(Subject.name.asc()).all()
        elif only_mine:
            subjects = Subject.query.filter_by(instructor_id=user.id).order_by(Subject.name.asc()).all()
        else:
            subjects = Subject.query.filter(
                (Subject.instructor_id == user.id) |
                (Subject.student_id.in_(assigned_student_ids))
            ).order_by(Subject.name.asc()).all()
    else:
        # Admin can view all subjects
        if student_id_filter:
            subjects = Subject.query.filter_by(student_id=student_id_filter).order_by(Subject.name.asc()).all()
        else:
            subjects = Subject.query.order_by(Subject.name.asc()).all()

    output = []
    for s in subjects:
        data = s.to_dict(current_user=user)
        if include_topics:
            data['topics'] = [t.to_dict() for t in s.topics]
        output.append(data)

    return jsonify({'subjects': output}), 200

@subjects_bp.route('/<int:subject_id>', methods=['GET'])
@token_required
def get_subject_detail(subject_id):
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    # Security check: if subject is a private student subject, only student or authorized instructor can view
    user = request.current_user
    if user.role == 'student' and subject.student_id and subject.student_id != user.id:
        return jsonify({'error': 'Unauthorized to view another student\'s private subject.'}), 403
    elif user.role == 'instructor' and subject.student_id:
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(user.id, subject):
            return jsonify({'error': 'Unauthorized to view unassigned student\'s private subject.'}), 403

    topics = Topic.query.filter_by(subject_id=subject_id).order_by(Topic.order_index.asc()).all()
    data = subject.to_dict(current_user=user)
    data['topics'] = [t.to_dict() for t in topics]
    return jsonify({'subject': data}), 200

@subjects_bp.route('', methods=['POST'])
@token_required
def create_subject():
    user = request.current_user
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    code = (data.get('code') or '').strip().upper()
    description = (data.get('description') or '').strip()
    academic_term = (data.get('academic_term') or data.get('semester') or '').strip()

    if not name:
        return jsonify({'error': 'Subject name is required'}), 400

    normalized_name = normalize_academic_name(name)

    # Duplicate prevention per role / owner
    if user.role == 'student':
        existing_student_subjects = Subject.query.filter_by(student_id=user.id).all()
        for s in existing_student_subjects:
            if normalize_academic_name(s.name) == normalized_name:
                return jsonify({'error': f"You have already added a subject named '{s.name}'. Duplicate subjects are not permitted."}), 409
        student_id = user.id
        instructor_id = None
    elif user.role == 'instructor':
        existing_inst_subjects = Subject.query.filter_by(instructor_id=user.id).all()
        for s in existing_inst_subjects:
            if normalize_academic_name(s.name) == normalized_name:
                return jsonify({'error': f"You already teach a subject named '{s.name}'."}), 409
        instructor_id = user.id
        student_id = None
    else:
        # Admin
        instructor_id = data.get('instructor_id') or user.id
        student_id = None

    # Code generation and uniqueness handling
    if not code:
        words = [w for w in name.split() if w and w[0].isalnum()]
        base_code = "".join([w[0].upper() for w in words])[:4]
        if not base_code:
            base_code = "SUB"
        suffix = 101
        candidate_code = f"{base_code}{suffix}"
        while Subject.query.filter_by(code=candidate_code).first():
            suffix += 1
            candidate_code = f"{base_code}{suffix}"
        code = candidate_code
    else:
        # Check global code uniqueness
        existing_code_subject = Subject.query.filter_by(code=code).first()
        if existing_code_subject:
            if user.role == 'student':
                # Allow different students to use the same code by namespacing safely in the database
                candidate_code = f"{code}-S{user.id}"
                counter = 1
                while Subject.query.filter_by(code=candidate_code).first():
                    candidate_code = f"{code}-S{user.id}-{counter}"
                    counter += 1
                code = candidate_code
            else:
                return jsonify({'error': f'Subject with code {code} already exists'}), 409

    subject = Subject(
        code=code,
        name=name,
        description=description,
        academic_term=academic_term if academic_term else None,
        instructor_id=instructor_id,
        student_id=student_id
    )
    db.session.add(subject)
    db.session.commit()

    return jsonify({'message': 'Subject created successfully', 'subject': subject.to_dict()}), 201

@subjects_bp.route('/<int:subject_id>', methods=['PUT'])
@token_required
def update_subject(subject_id):
    user = request.current_user
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    # Authorization
    is_admin = user.role == 'admin'
    is_inst_owner = user.role == 'instructor' and subject.instructor_id == user.id
    is_student_owner = user.role == 'student' and subject.student_id == user.id

    if not (is_admin or is_inst_owner or is_student_owner):
        return jsonify({'error': 'Unauthorized to modify this subject.'}), 403

    data = request.get_json() or {}
    new_name = (data.get('name') or '').strip()

    if new_name and new_name != subject.name:
        normalized = re.sub(r'\s+', ' ', new_name).lower()
        if user.role == 'student':
            others = Subject.query.filter(Subject.student_id == user.id, Subject.id != subject.id).all()
            if any(re.sub(r'\s+', ' ', s.name).lower() == normalized for s in others):
                return jsonify({'error': f"You already have another subject named '{new_name}'."}), 409
        elif user.role == 'instructor':
            others = Subject.query.filter(Subject.instructor_id == user.id, Subject.id != subject.id).all()
            if any(re.sub(r'\s+', ' ', s.name).lower() == normalized for s in others):
                return jsonify({'error': f"You already teach another subject named '{new_name}'."}), 409
        subject.name = new_name

    if 'code' in data and data['code'].strip():
        new_code = data['code'].strip().upper()
        if new_code != subject.code:
            existing = Subject.query.filter_by(code=new_code).first()
            if existing and existing.id != subject.id:
                if user.role == 'student':
                    new_code = f"{new_code}-S{user.id}"
                else:
                    return jsonify({'error': f'Subject with code {new_code} already exists'}), 409
            subject.code = new_code

    if 'description' in data:
        subject.description = data['description'].strip()
    if 'academic_term' in data or 'semester' in data:
        term = (data.get('academic_term') or data.get('semester') or '').strip()
        subject.academic_term = term if term else None
    if 'instructor_id' in data and is_admin:
        subject.instructor_id = data['instructor_id']

    db.session.commit()
    return jsonify({'message': 'Subject updated successfully', 'subject': subject.to_dict()}), 200

@subjects_bp.route('/<int:subject_id>', methods=['DELETE'])
@token_required
def delete_subject(subject_id):
    user = request.current_user
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    is_admin = user.role == 'admin'
    is_inst_owner = user.role == 'instructor' and subject.instructor_id == user.id
    is_student_owner = user.role == 'student' and subject.student_id == user.id

    if not (is_admin or is_inst_owner or is_student_owner):
        return jsonify({'error': 'Unauthorized to delete this subject.'}), 403

    # Safeguard check for linked student records
    linked_assessments = len(subject.assessments)
    linked_predictions = len(subject.predictions)
    data = request.get_json(silent=True) or {}
    force = request.args.get('force') == 'true' or data.get('force') is True

    if (linked_assessments > 0 or linked_predictions > 0) and not force:
        return jsonify({
            'error': f'Subject is linked to {linked_assessments} assessment(s) and {linked_predictions} student prediction(s). Confirm deletion to proceed.',
            'has_linked_records': True,
            'linked_assessments': linked_assessments,
            'linked_predictions': linked_predictions
        }), 400

    db.session.delete(subject)
    db.session.commit()
    return jsonify({'message': 'Subject deleted successfully'}), 200

# --- Topic Routes ---

@subjects_bp.route('/<int:subject_id>/topics', methods=['GET'])
@token_required
def get_subject_topics(subject_id):
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    user = request.current_user
    if user.role == 'student' and subject.student_id and subject.student_id != user.id:
        return jsonify({'error': 'Unauthorized to view topics of another student\'s private subject.'}), 403
    elif user.role == 'instructor' and subject.student_id:
        from backend.models.academic import is_instructor_authorized_for_subject
        if not is_instructor_authorized_for_subject(user.id, subject):
            return jsonify({'error': 'Unauthorized to view topics of an unassigned student.'}), 403

    topics = Topic.query.filter_by(subject_id=subject_id).order_by(Topic.order_index.asc()).all()
    return jsonify({'topics': [t.to_dict() for t in topics]}), 200

@subjects_bp.route('/<int:subject_id>/topics', methods=['POST'])
@token_required
def create_topic(subject_id):
    user = request.current_user
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify({'error': 'Subject not found'}), 404

    from backend.models.academic import is_instructor_authorized_for_subject
    is_admin = user.role == 'admin'
    is_inst_owner = user.role == 'instructor' and is_instructor_authorized_for_subject(user.id, subject)
    is_student_owner = user.role == 'student' and subject.student_id == user.id

    if not (is_admin or is_inst_owner or is_student_owner):
        return jsonify({'error': 'Unauthorized to add topics to this subject.'}), 403

    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    description = (data.get('description') or '').strip()
    learning_objectives = (data.get('learning_objectives') or '').strip()
    difficulty_level = (data.get('difficulty_level') or 'intermediate').strip().lower()
    order_index = int(data.get('order_index') or 1)
    resources = (data.get('resources') or '').strip()

    if not name:
        return jsonify({'error': 'Topic name is required'}), 400

    # Duplicate topic prevention under same subject (Unicode-normalized, case-insensitive)
    normalized_name = normalize_academic_name(name)
    for existing_t in subject.topics:
        if normalize_academic_name(existing_t.name) == normalized_name:
            return jsonify({'error': f"Topic '{name}' already exists in this subject."}), 409

    topic = Topic(
        subject_id=subject_id,
        name=name,
        description=description,
        learning_objectives=learning_objectives,
        difficulty_level=difficulty_level,
        order_index=order_index,
        resources=resources
    )
    db.session.add(topic)
    db.session.commit()

    return jsonify({'message': 'Topic created successfully', 'topic': topic.to_dict()}), 201

@subjects_bp.route('/topics/<int:topic_id>', methods=['PUT'])
@token_required
def update_topic(topic_id):
    user = request.current_user
    topic = db.session.get(Topic, topic_id)
    if not topic:
        return jsonify({'error': 'Topic not found'}), 404

    from backend.models.academic import is_instructor_authorized_for_subject
    is_admin = user.role == 'admin'
    is_inst_owner = user.role == 'instructor' and is_instructor_authorized_for_subject(user.id, topic.subject)
    is_student_owner = user.role == 'student' and topic.subject.student_id == user.id

    if not (is_admin or is_inst_owner or is_student_owner):
        return jsonify({'error': 'Unauthorized to modify this topic.'}), 403

    data = request.get_json() or {}
    if 'name' in data and data['name'].strip():
        new_name = data['name'].strip()
        normalized_name = re.sub(r'\s+', ' ', new_name).lower()
        for other in topic.subject.topics:
            if other.id != topic.id and re.sub(r'\s+', ' ', other.name).lower() == normalized_name:
                return jsonify({'error': f"Topic '{new_name}' already exists in this subject."}), 409
        topic.name = new_name

    if 'description' in data: topic.description = data['description'].strip()
    if 'learning_objectives' in data: topic.learning_objectives = data['learning_objectives'].strip()
    if 'difficulty_level' in data: topic.difficulty_level = data['difficulty_level'].strip().lower()
    if 'order_index' in data: topic.order_index = int(data['order_index'])
    if 'resources' in data: topic.resources = data['resources'].strip()

    db.session.commit()
    return jsonify({'message': 'Topic updated successfully', 'topic': topic.to_dict()}), 200

@subjects_bp.route('/topics/<int:topic_id>', methods=['DELETE'])
@token_required
def delete_topic(topic_id):
    user = request.current_user
    topic = db.session.get(Topic, topic_id)
    if not topic:
        return jsonify({'error': 'Topic not found'}), 404

    from backend.models.academic import is_instructor_authorized_for_subject
    is_admin = user.role == 'admin'
    is_inst_owner = user.role == 'instructor' and is_instructor_authorized_for_subject(user.id, topic.subject)
    is_student_owner = user.role == 'student' and topic.subject.student_id == user.id

    if not (is_admin or is_inst_owner or is_student_owner):
        return jsonify({'error': 'Unauthorized to delete this topic.'}), 403

    linked_assessments = len(topic.assessments)
    linked_predictions = len(topic.predictions)
    data = request.get_json(silent=True) or {}
    force = request.args.get('force') == 'true' or data.get('force') is True

    if (linked_assessments > 0 or linked_predictions > 0) and not force:
        return jsonify({
            'error': f'Topic is linked to {linked_assessments} assessment(s) and {linked_predictions} student prediction(s). Confirm deletion to proceed.',
            'has_linked_records': True,
            'linked_assessments': linked_assessments,
            'linked_predictions': linked_predictions
        }), 400

    db.session.delete(topic)
    db.session.commit()
    return jsonify({'message': 'Topic deleted successfully'}), 200
