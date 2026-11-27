from datetime import datetime
from flask import Blueprint, request, jsonify
from backend.extensions import db
from backend.models.user import User
from backend.models.academic import StudentInstructorAssignment
from backend.services.notification_service import create_notification
from backend.utils.decorators import token_required, roles_required

assignments_bp = Blueprint('assignments', __name__)


@assignments_bp.route('/admin/assignments', methods=['GET'])
@token_required
@roles_required('admin')
def list_assignments():
    """Admin endpoint to list all student-instructor assignments."""
    student_id = request.args.get('student_id', type=int)
    instructor_id = request.args.get('instructor_id', type=int)

    query = StudentInstructorAssignment.query
    if student_id:
        query = query.filter_by(student_id=student_id)
    if instructor_id:
        query = query.filter_by(instructor_id=instructor_id)

    assignments = query.order_by(StudentInstructorAssignment.created_at.desc()).all()
    return jsonify({
        'assignments': [a.to_dict() for a in assignments],
        'total': len(assignments)
    }), 200


@assignments_bp.route('/admin/assignments', methods=['POST'])
@token_required
@roles_required('admin')
def create_assignment():
    """Admin endpoint to assign an instructor to a student."""
    data = request.get_json() or {}
    student_id = data.get('student_id')
    instructor_id = data.get('instructor_id')
    notes = (data.get('notes') or '').strip()

    if not student_id or not instructor_id:
        return jsonify({'error': 'student_id and instructor_id are both required.'}), 400

    try:
        student_id = int(student_id)
        instructor_id = int(instructor_id)
    except ValueError:
        return jsonify({'error': 'student_id and instructor_id must be integers.'}), 400

    student = db.session.get(User, student_id)
    if not student or student.role != 'student':
        return jsonify({'error': 'Valid student account not found for student_id.'}), 404

    instructor = db.session.get(User, instructor_id)
    if not instructor or instructor.role != 'instructor':
        return jsonify({'error': 'Valid instructor account not found. Only authorized instructors can be assigned to students.'}), 400

    # Duplicate assignment check
    existing = StudentInstructorAssignment.query.filter_by(
        student_id=student_id,
        instructor_id=instructor_id
    ).first()

    if existing:
        return jsonify({'error': f"Student '{student.full_name}' is already assigned to Instructor '{instructor.full_name}'."}), 409

    assignment = StudentInstructorAssignment(
        student_id=student_id,
        instructor_id=instructor_id,
        assigned_by_id=request.current_user.id,
        notes=notes,
        created_at=datetime.utcnow()
    )
    db.session.add(assignment)
    db.session.commit()

    # Deliver notifications in MongoDB Atlas
    create_notification(
        user_id=student.id,
        title="Academic Mentor Assigned",
        message=f"Instructor {instructor.full_name} ({instructor.email}) has been assigned as your academic mentor.",
        notification_type='academic',
        link_url='/student/subjects'
    )

    create_notification(
        user_id=instructor.id,
        title="New Student Assigned",
        message=f"Student {student.full_name} ({student.email}) has been assigned to your academic cohort.",
        notification_type='academic',
        link_url=f"/instructor/students/{student.id}"
    )

    return jsonify({
        'message': f"Instructor '{instructor.full_name}' successfully assigned to student '{student.full_name}'.",
        'assignment': assignment.to_dict()
    }), 201


@assignments_bp.route('/admin/assignments/<int:assignment_id>', methods=['DELETE'])
@token_required
@roles_required('admin')
def delete_assignment(assignment_id):
    """Admin endpoint to remove an assignment."""
    assignment = db.session.get(StudentInstructorAssignment, assignment_id)
    if not assignment:
        return jsonify({'error': 'Assignment record not found.'}), 404

    db.session.delete(assignment)
    db.session.commit()
    return jsonify({'message': 'Assignment removed successfully.'}), 200


@assignments_bp.route('/instructor/students', methods=['GET'])
@token_required
@roles_required('instructor')
def get_instructor_students():
    """Return all students assigned to the current logged-in instructor."""
    assignments = StudentInstructorAssignment.query.filter_by(instructor_id=request.current_user.id).all()
    student_ids = [a.student_id for a in assignments if a.student_id is not None]
    
    if not student_ids:
        return jsonify({'students': [], 'total': 0}), 200

    students = User.query.filter(User.id.in_(student_ids), User.is_active == True).order_by(User.full_name.asc()).all()
    return jsonify({
        'students': [s.to_dict() for s in students],
        'total': len(students)
    }), 200


@assignments_bp.route('/student/instructors', methods=['GET'])
@token_required
@roles_required('student')
def get_student_instructors():
    """Return all instructors assigned to the current logged-in student."""
    assignments = StudentInstructorAssignment.query.filter_by(student_id=request.current_user.id).all()
    instructor_ids = [a.instructor_id for a in assignments if a.instructor_id is not None]

    if not instructor_ids:
        return jsonify({'instructors': [], 'total': 0}), 200

    instructors = User.query.filter(User.id.in_(instructor_ids), User.is_active == True).order_by(User.full_name.asc()).all()
    return jsonify({
        'instructors': [i.to_dict() for i in instructors],
        'total': len(instructors)
    }), 200

