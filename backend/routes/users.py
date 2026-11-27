import os
import uuid
from flask import Blueprint, request, jsonify, current_app, send_file
from werkzeug.utils import secure_filename
from backend.extensions import db
from backend.models.user import User
from backend.utils.decorators import token_required, roles_required

users_bp = Blueprint('users', __name__)

@users_bp.route('', methods=['GET'])
@token_required
@roles_required('admin')
def list_users():
    role_filter = request.args.get('role')
    search = request.args.get('search', '').strip()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))

    query = User.query

    if role_filter:
        query = query.filter(User.role.ilike(role_filter.strip()))

    if search:
        query = query.filter(
            (User.username.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%')) |
            (User.full_name.ilike(f'%{search}%'))
        )

    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'users': [u.to_dict() for u in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page
    }), 200

@users_bp.route('', methods=['POST'])
@token_required
@roles_required('admin')
def admin_create_user():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password', '')
    full_name = (data.get('full_name') or '').strip()
    role = (data.get('role') or 'student').strip().lower()

    if not username or not email or not password or not full_name:
        return jsonify({'error': 'Username, email, password, and full name are required.'}), 400

    if role not in ['student', 'instructor', 'admin']:
        return jsonify({'error': "Role must be 'student', 'instructor', or 'admin'."}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long.'}), 400

    if User.query.filter(User.username.ilike(username)).first():
        return jsonify({'error': 'Username is already taken.'}), 409

    if User.query.filter(User.email.ilike(email)).first():
        return jsonify({'error': 'Email is already registered.'}), 409

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        role=role,
        is_active=True
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        'message': f"User account '{user.full_name}' created successfully.",
        'user': user.to_dict()
    }), 201

@users_bp.route('/students', methods=['GET'])
@token_required
@roles_required('instructor', 'admin')
def list_students():
    search = request.args.get('search', '').strip()
    user = request.current_user

    if user.role.lower() == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids
        assigned_ids = get_instructor_assigned_student_ids(user.id)
        if not assigned_ids:
            return jsonify({'students': []}), 200
        query = User.query.filter(User.role.ilike('student'), User.is_active != False, User.id.in_(assigned_ids))
    else:
        query = User.query.filter(User.role.ilike('student'), User.is_active != False)

    if search:
        query = query.filter(
            (User.username.ilike(f'%{search}%')) |
            (User.full_name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%'))
        )

    students = query.order_by(User.full_name.asc()).all()
    return jsonify({
        'students': [s.to_dict() for s in students]
    }), 200

@users_bp.route('/profile', methods=['GET'])
@token_required
def get_my_profile():
    """
    Returns comprehensive profile data for the authenticated user, including
    enrolled subjects, assigned mentors, learning statistics, and AI insights.
    """
    user = request.current_user
    from backend.models.academic import (
        Subject, StudentAssessmentResult, PracticeQuizAttempt,
        get_student_assigned_instructor_ids
    )
    from backend.models.support import StudyRecommendation
    from backend.models.ml_records import PredictionRecord

    enrolled_subjects = []
    assigned_instructors = []
    academic_summary = {}
    learning_insights = {
        'latest_prediction': None,
        'weak_topics': [],
        'top_recommendations': []
    }

    if user.role == 'student':
        inst_ids = get_student_assigned_instructor_ids(user.id)
        if inst_ids:
            instructors = User.query.filter(User.role == 'instructor', User.id.in_(inst_ids)).all()
            assigned_instructors = [{
                'id': i.id,
                'full_name': i.full_name,
                'email': i.email
            } for i in instructors]
            subjects = Subject.query.filter(
                (Subject.student_id == user.id) |
                ((Subject.instructor_id.in_(inst_ids)) & (Subject.student_id == None))
            ).all()
        else:
            subjects = Subject.query.filter_by(student_id=user.id).all()

        enrolled_subjects = [{
            'id': s.id,
            'name': s.name,
            'code': s.code,
            'topic_count': len(s.topics),
            'instructor_name': User.query.get(s.instructor_id).full_name if s.instructor_id else 'Independent Study'
        } for s in subjects]

        formal_results = StudentAssessmentResult.query.filter_by(student_id=user.id).all()
        formal_scores = [r.percentage for r in formal_results if r.completion_status == 'completed']
        formal_avg = round(sum(formal_scores) / len(formal_scores), 1) if formal_scores else 0.0

        practice_attempts = PracticeQuizAttempt.query.filter_by(student_id=user.id).all()
        practice_scores = [p.percentage for p in practice_attempts]
        practice_avg = round(sum(practice_scores) / len(practice_scores), 1) if practice_scores else 0.0

        recs = StudyRecommendation.query.filter_by(student_id=user.id).all()
        completed_recs = sum(1 for r in recs if getattr(r, 'is_completed', False))

        # Identify Weak Topics (High predicted difficulty or score < 50%)
        weak_topics = []
        seen_weak_topic_ids = set()

        high_preds = PredictionRecord.query.filter_by(student_id=user.id, predicted_difficulty='High').all()
        for p in high_preds:
            if p.topic_id and p.topic_id not in seen_weak_topic_ids:
                seen_weak_topic_ids.add(p.topic_id)
                weak_topics.append({
                    'topic_id': p.topic_id,
                    'topic_name': p.topic.name if p.topic else 'Topic',
                    'subject_name': p.subject.name if p.subject else 'Subject',
                    'reason': f"High predicted difficulty ({round(float(p.difficulty_score or 0) * 100)}% severity risk)"
                })

        for r in formal_results:
            if r.percentage < 50.0 and r.topic_id and r.topic_id not in seen_weak_topic_ids:
                seen_weak_topic_ids.add(r.topic_id)
                weak_topics.append({
                    'topic_id': r.topic_id,
                    'topic_name': r.topic_name or 'Topic',
                    'subject_name': r.subject_name or 'Subject',
                    'reason': f"Assessment score below threshold ({r.percentage}%)"
                })

        # Latest ML difficulty prediction
        latest_pred = (
            PredictionRecord.query.filter_by(student_id=user.id)
            .order_by(PredictionRecord.created_at.desc())
            .first()
        )
        latest_prediction_data = None
        if latest_pred:
            latest_prediction_data = {
                'id': latest_pred.id,
                'topic_name': latest_pred.topic.name if latest_pred.topic else 'Topic',
                'subject_name': latest_pred.subject.name if latest_pred.subject else 'Subject',
                'predicted_difficulty': latest_pred.predicted_difficulty,
                'difficulty_score': round(float(latest_pred.difficulty_score or 0.0) * 100, 1),
                'probability_low': round(float(latest_pred.probability_low or 0.0) * 100, 1),
                'probability_moderate': round(float(latest_pred.probability_moderate or 0.0) * 100, 1),
                'probability_high': round(float(latest_pred.probability_high or 0.0) * 100, 1),
                'model_version': latest_pred.model_version or 'v1.0.0-production-baseline',
                'created_at': str(latest_pred.created_at) if latest_pred.created_at else None
            }

        # Top pending recommendations
        top_recs = [
            r.to_dict() for r in StudyRecommendation.query.filter_by(student_id=user.id)
            .filter_by(is_completed=False)
            .order_by(StudyRecommendation.created_at.desc())
            .limit(3)
            .all()
        ]

        academic_summary = {
            'total_enrolled_subjects': len(enrolled_subjects),
            'formal_assessments_count': len(formal_results),
            'formal_average_score': formal_avg,
            'practice_quizzes_count': len(practice_attempts),
            'practice_average_score': practice_avg,
            'combined_quiz_average': round((formal_avg + practice_avg) / 2, 1) if (formal_scores and practice_scores) else (formal_avg or practice_avg),
            'recommendations_completed': completed_recs,
            'total_recommendations': len(recs),
            'weak_topics_count': len(weak_topics)
        }

        learning_insights = {
            'latest_prediction': latest_prediction_data,
            'weak_topics': weak_topics[:5],
            'top_recommendations': top_recs
        }

    assigned_students = []
    taught_subjects = []
    instructor_stats = {}

    if user.role == 'instructor':
        from backend.models.academic import get_instructor_assigned_student_ids, Subject, Assessment
        assigned_student_ids = get_instructor_assigned_student_ids(user.id)
        if assigned_student_ids:
            st_users = User.query.filter(User.id.in_(assigned_student_ids), User.is_active == True).all()
            assigned_students = [{
                'id': s.id,
                'full_name': s.full_name,
                'email': s.email,
                'username': s.username,
                'avatar_url': getattr(s, 'avatar_url', None) or (s._doc.get('avatar_url') if hasattr(s, '_doc') else None)
            } for s in st_users]

        subjects = Subject.query.filter_by(instructor_id=user.id).all()
        taught_subjects = [{
            'id': s.id,
            'name': s.name,
            'code': s.code,
            'topic_count': len(s.topics),
            'topics': [{'id': t.id, 'name': t.name} for t in s.topics]
        } for s in subjects]

        published_assessments = Assessment.query.filter_by(created_by=user.id).all()
        total_evaluations = sum(len(a.results) for a in published_assessments)

        instructor_stats = {
            'total_assigned_students': len(assigned_students),
            'total_taught_subjects': len(taught_subjects),
            'total_published_assessments': len(published_assessments),
            'total_student_evaluations': total_evaluations
        }

    return jsonify({
        'user': user.to_dict(),
        'enrolled_subjects': enrolled_subjects,
        'assigned_instructors': assigned_instructors,
        'academic_summary': academic_summary,
        'learning_insights': learning_insights,
        'assigned_students': assigned_students,
        'taught_subjects': taught_subjects,
        'instructor_stats': instructor_stats
    }), 200

@users_bp.route('/profile', methods=['PUT'])
@token_required
def update_my_profile():
    """Allows an authenticated user to update their editable profile & academic identity fields."""
    user = request.current_user
    data = request.get_json() or {}
    full_name = (data.get('full_name') or '').strip()

    if not full_name:
        return jsonify({'error': 'Full name cannot be blank.'}), 400

    user.full_name = full_name

    # Optional student and instructor editable academic identity fields
    if 'institution' in data:
        user.institution = (data.get('institution') or '').strip()
    if 'department' in data:
        user.department = (data.get('department') or '').strip()
    if 'program' in data:
        user.program = (data.get('program') or '').strip()
    if 'academic_year' in data:
        user.academic_year = (data.get('academic_year') or '').strip()
    if 'designation' in data:
        user.designation = (data.get('designation') or '').strip()
    if 'specialization' in data:
        user.specialization = (data.get('specialization') or '').strip()
    if 'qualifications' in data:
        user.qualifications = (data.get('qualifications') or '').strip()
    if 'experience_years' in data:
        user.experience_years = (data.get('experience_years') or '').strip()
    if 'phone' in data:
        user.phone = (data.get('phone') or '').strip()
    if 'bio' in data:
        user.bio = (data.get('bio') or '').strip()

    db.session.commit()
    return jsonify({
        'message': 'Academic profile updated successfully.',
        'user': user.to_dict()
    }), 200

@users_bp.route('/profile/avatar', methods=['POST'])
@token_required
def upload_avatar():
    """Secure profile photo upload with file-type, size, and disk storage validation."""
    user = request.current_user
    if 'avatar' not in request.files:
        return jsonify({'error': 'No image file found in upload request.'}), 400

    file = request.files['avatar']
    if not file or file.filename == '':
        return jsonify({'error': 'No image file selected.'}), 400

    allowed_exts = {'png', 'jpg', 'jpeg', 'webp'}
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in allowed_exts:
        return jsonify({'error': f'Invalid image format. Allowed formats: {", ".join(allowed_exts).upper()}'}), 400

    # Max size 5 MB
    file.seek(0, os.SEEK_END)
    size_bytes = file.tell()
    file.seek(0)
    if size_bytes > 5 * 1024 * 1024:
        return jsonify({'error': 'Profile image exceeds 5 MB file size limit.'}), 400

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
    os.makedirs(upload_dir, exist_ok=True)

    # Remove previous avatar file if exists on disk
    old_avatar = getattr(user, 'avatar_url', None) or (user._doc.get('avatar_url') if hasattr(user, '_doc') else None)
    if old_avatar and '/api/users/avatar/' in old_avatar:
        old_filename = old_avatar.split('/api/users/avatar/')[-1]
        old_path = os.path.join(upload_dir, secure_filename(old_filename))
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass

    unique_filename = f"avatar_u{user.id}_{uuid.uuid4().hex[:12]}.{ext}"
    safe_path = os.path.join(upload_dir, unique_filename)
    file.save(safe_path)

    avatar_url = f"/api/users/avatar/{unique_filename}"
    user.avatar_url = avatar_url
    db.session.commit()

    return jsonify({
        'message': 'Profile photo uploaded and updated successfully.',
        'avatar_url': avatar_url,
        'user': user.to_dict()
    }), 200

@users_bp.route('/profile/avatar', methods=['DELETE'])
@token_required
def remove_avatar():
    """Removes student profile photo and resets to default initials avatar."""
    user = request.current_user
    old_avatar = getattr(user, 'avatar_url', None) or (user._doc.get('avatar_url') if hasattr(user, '_doc') else None)
    if old_avatar and '/api/users/avatar/' in old_avatar:
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
        old_filename = old_avatar.split('/api/users/avatar/')[-1]
        old_path = os.path.join(upload_dir, secure_filename(old_filename))
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass

    user.avatar_url = None
    db.session.commit()
    return jsonify({
        'message': 'Profile photo removed. Initial avatar restored.',
        'user': user.to_dict()
    }), 200

@users_bp.route('/avatar/<filename>', methods=['GET'])
def get_avatar_file(filename):
    """Serves uploaded user avatar files securely."""
    safe_name = secure_filename(filename)
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
    file_path = os.path.join(upload_dir, safe_name)
    if not os.path.exists(file_path):
        return jsonify({'error': 'Avatar image file not found.'}), 404
    return send_file(file_path)

@users_bp.route('/<int:user_id>', methods=['GET'])
@token_required
def get_user_detail(user_id):
    current = request.current_user
    if current.role == 'student' and current.id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    elif current.role == 'instructor' and current.id != user_id:
        from backend.models.academic import is_instructor_authorized_for_student
        if not is_instructor_authorized_for_student(current.id, user_id):
            return jsonify({'error': 'Unauthorized: Student is not assigned to you.'}), 403
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({'user': user.to_dict()}), 200

@users_bp.route('/<int:user_id>/role', methods=['PUT'])
@token_required
@roles_required('admin')
def update_user_role(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json() or {}
    new_role = data.get('role')
    if new_role not in ['student', 'instructor', 'admin']:
        return jsonify({'error': "Invalid role. Must be 'student', 'instructor', or 'admin'"}), 400

    user.role = new_role
    db.session.commit()
    return jsonify({'message': f'Role updated to {new_role}', 'user': user.to_dict()}), 200

@users_bp.route('/<int:user_id>/status', methods=['PUT'])
@token_required
@roles_required('admin')
def toggle_user_status(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Prevent admin from deactivating themselves
    if user.id == request.current_user.id:
        return jsonify({'error': 'Cannot deactivate your own account'}), 400

    data = request.get_json() or {}
    is_active = data.get('is_active')
    if is_active is None:
        user.is_active = not user.is_active
    else:
        user.is_active = bool(is_active)

    db.session.commit()
    return jsonify({'message': f"User status changed to {'active' if user.is_active else 'inactive'}", 'user': user.to_dict()}), 200
