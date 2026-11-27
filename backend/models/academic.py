import json
from datetime import datetime
from backend.extensions import db

class Subject(db.Model):
    __tablename__ = 'subjects'

    @property
    def instructor(self):
        if not self.instructor_id:
            return None
        from backend.models.user import User
        return User.query.get(self.instructor_id)

    @property
    def student(self):
        if not self.student_id:
            return None
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def topics(self):
        return Topic.query.filter_by(subject_id=self.id).order_by('order_index').all()

    @property
    def assessments(self):
        return Assessment.query.filter_by(subject_id=self.id).all()

    @property
    def predictions(self):
        from backend.models.ml_records import PredictionRecord
        return PredictionRecord.query.filter_by(subject_id=self.id).all()

    def to_dict(self, current_user=None):
        source = 'Curriculum Subject'
        if self.student_id:
            source = 'My Subject' if (current_user and current_user.id == self.student_id) else (self.student.full_name if self.student else f"Student #{self.student_id}")
        elif self.instructor:
            source = f"Assigned by {self.instructor.full_name}"

        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'description': self.description,
            'academic_term': self.academic_term,
            'instructor_id': self.instructor_id,
            'instructor_name': self.instructor.full_name if self.instructor else None,
            'student_id': self.student_id,
            'student_name': self.student.full_name if self.student else None,
            'is_student_created': bool(self.student_id),
            'source': source,
            'topic_count': len(self.topics),
            'created_at': str(self.created_at) if self.created_at else None,
            'updated_at': str(self.updated_at) if self.updated_at else None
        }


class Topic(db.Model):
    __tablename__ = 'topics'

    @property
    def subject(self):
        return Subject.query.get(self.subject_id)

    @property
    def assessments(self):
        return Assessment.query.filter_by(topic_id=self.id).all()

    @property
    def predictions(self):
        from backend.models.ml_records import PredictionRecord
        return PredictionRecord.query.filter_by(topic_id=self.id).all()

    @property
    def materials(self):
        return TopicMaterial.query.filter_by(topic_id=self.id).all()

    def to_dict(self):
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else None,
            'name': self.name,
            'description': self.description,
            'learning_objectives': self.learning_objectives,
            'difficulty_level': self.difficulty_level or 'intermediate',
            'order_index': self.order_index or 1,
            'resources': self.resources,
            'assessment_count': len(self.assessments),
            'created_at': str(self.created_at) if self.created_at else None,
            'updated_at': str(self.updated_at) if self.updated_at else None
        }


class Assessment(db.Model):
    __tablename__ = 'assessments'

    @property
    def subject(self):
        return Subject.query.get(self.subject_id)

    @property
    def topic(self):
        if not self.topic_id:
            return None
        return Topic.query.get(self.topic_id)

    @property
    def target_student(self):
        if not self.target_student_id:
            return None
        from backend.models.user import User
        return User.query.get(self.target_student_id)

    @property
    def results(self):
        return StudentAssessmentResult.query.filter_by(assessment_id=self.id).all()

    def to_dict(self):
        questions = []
        if self.questions_data:
            if isinstance(self.questions_data, list):
                questions = self.questions_data
            elif isinstance(self.questions_data, str):
                try:
                    questions = json.loads(self.questions_data)
                except Exception:
                    questions = []

        target_st = self.target_student
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else None,
            'topic_id': self.topic_id,
            'topic_name': self.topic.name if self.topic else 'General Subject',
            'title': self.title,
            'assessment_type': self.assessment_type,
            'max_marks': float(self.max_marks or 100.0),
            'passing_marks': float(self.passing_marks or 40.0),
            'weightage': float(self.weightage or 1.0),
            'assessment_date': str(self.assessment_date) if self.assessment_date else None,
            'instructions': self.instructions,
            'questions': questions,
            'has_questions': bool(questions),
            'target_student_id': self.target_student_id,
            'target_student_name': target_st.full_name if target_st else 'All Assigned Students (Course-wide)',
            'created_by': self.created_by,
            'submissions_count': len(self.results),
            'created_at': str(self.created_at) if self.created_at else None
        }


class StudentAssessmentResult(db.Model):
    __tablename__ = 'student_assessment_results'

    @property
    def student(self):
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def assessment(self):
        return Assessment.query.get(self.assessment_id)

    def to_dict(self):
        answers = None
        if self.submission_answers:
            if isinstance(self.submission_answers, (dict, list)):
                answers = self.submission_answers
            elif isinstance(self.submission_answers, str):
                try:
                    answers = json.loads(self.submission_answers)
                except Exception:
                    answers = self.submission_answers

        assess = self.assessment
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.full_name if self.student else None,
            'assessment_id': self.assessment_id,
            'assessment_title': assess.title if assess else None,
            'assessment_type': assess.assessment_type if assess else None,
            'subject_id': assess.subject_id if assess else None,
            'subject_name': assess.subject.name if assess and assess.subject else None,
            'topic_id': assess.topic_id if assess else None,
            'topic_name': assess.topic.name if assess and assess.topic else None,
            'marks_obtained': float(self.marks_obtained or 0.0),
            'max_marks': float(assess.max_marks) if assess else 100.0,
            'percentage': round(float(self.percentage or 0.0), 2),
            'study_time_minutes': float(self.study_time_minutes or 60.0),
            'attempt_count': int(self.attempt_count or 1),
            'repeated_errors_count': int(self.repeated_errors_count or 0),
            'completion_status': self.completion_status or 'completed',
            'remarks': self.remarks,
            'submission_answers': answers,
            'submission_date': str(self.submission_date) if self.submission_date else None,
            'created_at': str(self.created_at) if self.created_at else None
        }


class TopicMaterial(db.Model):
    __tablename__ = 'topic_materials'

    @property
    def topic(self):
        return Topic.query.get(self.topic_id)

    @property
    def uploader(self):
        from backend.models.user import User
        return User.query.get(self.user_id)

    def to_dict(self):
        concepts = []
        if self.key_concepts:
            if isinstance(self.key_concepts, list):
                concepts = self.key_concepts
            elif isinstance(self.key_concepts, str):
                try:
                    concepts = json.loads(self.key_concepts)
                except Exception:
                    concepts = [k.strip() for k in self.key_concepts.split(',') if k.strip()]

        recommendations = []
        if self.study_recommendations:
            if isinstance(self.study_recommendations, list):
                recommendations = self.study_recommendations
            elif isinstance(self.study_recommendations, str):
                try:
                    recommendations = json.loads(self.study_recommendations)
                except Exception:
                    recommendations = [r.strip() for r in self.study_recommendations.split('\n') if r.strip()]

        size_bytes = int(self.file_size_bytes or 0)
        formatted_size = f"{round(size_bytes / 1024, 1)} KB" if size_bytes < 1024 * 1024 else f"{round(size_bytes / (1024 * 1024), 2)} MB"

        top = self.topic
        return {
            'id': self.id,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'subject_id': top.subject_id if top else None,
            'subject_name': top.subject.name if top and top.subject else None,
            'user_id': self.user_id,
            'uploader_name': self.uploader.full_name if self.uploader else None,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_type': self.file_type,
            'file_size_bytes': size_bytes,
            'file_size_formatted': formatted_size,
            'word_count': int(self.word_count or 0),
            'reading_time_minutes': float(self.reading_time_minutes or 0.0),
            'readability_score': round(float(self.readability_score), 1) if self.readability_score is not None else None,
            'estimated_difficulty': self.estimated_difficulty or 'Moderate',
            'summary': self.summary,
            'key_concepts': concepts,
            'study_recommendations': recommendations,
            'extracted_text_preview': self.extracted_text_preview,
            'created_at': str(self.created_at) if self.created_at else None,
            'updated_at': str(self.updated_at) if self.updated_at else None
        }


class StudentInstructorAssignment(db.Model):
    __tablename__ = 'student_instructor_assignments'

    @property
    def student(self):
        if not self.student_id:
            return None
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def instructor(self):
        if not self.instructor_id:
            return None
        from backend.models.user import User
        return User.query.get(self.instructor_id)

    @property
    def assigned_by(self):
        if not self.assigned_by_id:
            return None
        from backend.models.user import User
        return User.query.get(self.assigned_by_id)

    def to_dict(self):
        student_obj = self.student
        instructor_obj = self.instructor
        assigned_by_obj = self.assigned_by
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': student_obj.full_name if student_obj else None,
            'student_email': student_obj.email if student_obj else None,
            'student_username': student_obj.username if student_obj else None,
            'instructor_id': self.instructor_id,
            'instructor_name': instructor_obj.full_name if instructor_obj else None,
            'instructor_email': instructor_obj.email if instructor_obj else None,
            'instructor_username': instructor_obj.username if instructor_obj else None,
            'assigned_by_id': self.assigned_by_id,
            'assigned_by_name': assigned_by_obj.full_name if assigned_by_obj else None,
            'notes': self.notes or '',
            'created_at': str(self.created_at) if self.created_at else None
        }


class PracticeQuizSession(db.Model):
    __tablename__ = 'practice_quiz_sessions'

    @property
    def topic(self):
        return Topic.query.get(self.topic_id)

    @property
    def subject(self):
        return Subject.query.get(self.subject_id)

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'student_id': self.student_id,
            'subject_id': self.subject_id,
            'topic_id': self.topic_id,
            'difficulty': self.difficulty,
            'question_count': self.question_count,
            'ai_model': self.ai_model,
            'created_at': str(self.created_at) if self.created_at else None,
            'is_completed': bool(self.is_completed)
        }


class PracticeQuizAttempt(db.Model):
    __tablename__ = 'practice_quiz_attempts'

    @property
    def student(self):
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def topic(self):
        return Topic.query.get(self.topic_id)

    @property
    def subject(self):
        return Subject.query.get(self.subject_id)

    def to_dict(self):
        review = []
        if self.review_data:
            if isinstance(self.review_data, list):
                review = self.review_data
            elif isinstance(self.review_data, str):
                try:
                    review = json.loads(self.review_data)
                except Exception:
                    review = []

        sub = self.subject
        top = self.topic
        return {
            'id': self.id,
            'student_id': self.student_id,
            'session_id': self.session_id,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'title': self.title,
            'difficulty': self.difficulty or 'Medium',
            'question_count': int(self.question_count or 0),
            'correct_count': int(self.correct_count or 0),
            'marks_obtained': int(self.correct_count or 0),
            'score': float(self.score or 0.0),
            'max_marks': float(self.max_marks or self.question_count or 0.0),
            'percentage': float(self.percentage or 0.0),
            'is_pass': bool(self.is_pass),
            'ai_model': self.ai_model or 'AI-Powered Learning',
            'review': review,
            'study_time_minutes': float(self.study_time_minutes or 0.0),
            'created_at': str(self.created_at) if self.created_at else None
        }


def is_instructor_authorized_for_student(instructor_id, student_id):
    """Check if an instructor is assigned to a specific student."""
    if not instructor_id or not student_id:
        return False
    return bool(StudentInstructorAssignment.query.filter_by(
        student_id=int(student_id),
        instructor_id=int(instructor_id)
    ).first())


def get_instructor_assigned_student_ids(instructor_id):
    """Return list of student IDs assigned to this instructor."""
    if not instructor_id:
        return []
    assignments = StudentInstructorAssignment.query.filter_by(instructor_id=int(instructor_id)).all()
    return [a.student_id for a in assignments if a.student_id is not None]


def get_student_assigned_instructor_ids(student_id):
    """Return list of instructor IDs assigned to this student."""
    if not student_id:
        return []
    assignments = StudentInstructorAssignment.query.filter_by(student_id=int(student_id)).all()
    return [a.instructor_id for a in assignments if a.instructor_id is not None]


def is_instructor_authorized_for_subject(instructor_id, subject):
    """
    Check if an instructor is authorized to guide/grade/inspect a subject.
    Authorized if:
    - Instructor directly teaches it (subject.instructor_id == int(instructor_id))
    - OR subject was created by a student assigned to this instructor
    - OR subject is a public curriculum template (subject.student_id is None and subject.instructor_id is None)
    """
    if not subject or not instructor_id:
        return False
    if subject.instructor_id is not None:
        return subject.instructor_id == int(instructor_id)
    if subject.student_id is not None:
        return is_instructor_authorized_for_student(instructor_id, subject.student_id)
    return True

