from datetime import datetime
from backend.extensions import db

class StudyRecommendation(db.Model):
    __tablename__ = 'study_recommendations'

    @property
    def subject(self):
        from backend.models.academic import Subject
        return Subject.query.get(self.subject_id)

    @property
    def topic(self):
        from backend.models.academic import Topic
        return Topic.query.get(self.topic_id)

    @property
    def prediction(self):
        from backend.models.ml_records import PredictionRecord
        return PredictionRecord.query.get(self.prediction_id) if self.prediction_id else None

    def to_dict(self):
        sub = self.subject
        top = self.topic
        return {
            'id': self.id,
            'student_id': self.student_id,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'prediction_id': self.prediction_id,
            'reason': self.reason,
            'suggested_action': self.suggested_action,
            'priority': self.priority or 'medium',
            'resource_url': self.resource_url,
            'is_completed': bool(self.is_completed),
            'completed_at': str(self.completed_at) if self.completed_at else None,
            'created_at': str(self.created_at) if self.created_at else None
        }


class InstructorAlert(db.Model):
    __tablename__ = 'instructor_alerts'

    @property
    def student(self):
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def instructor(self):
        if not self.instructor_id:
            return None
        from backend.models.user import User
        return User.query.get(self.instructor_id)

    @property
    def subject(self):
        from backend.models.academic import Subject
        return Subject.query.get(self.subject_id)

    @property
    def topic(self):
        if not self.topic_id:
            return None
        from backend.models.academic import Topic
        return Topic.query.get(self.topic_id)

    @property
    def follow_ups(self):
        return AlertFollowUp.query.filter_by(alert_id=self.id).all()

    def to_dict(self):
        s = self.student
        inst = self.instructor
        sub = self.subject
        top = self.topic
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': s.full_name if s else None,
            'instructor_id': self.instructor_id,
            'instructor_name': inst.full_name if inst else None,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'alert_type': self.alert_type,
            'severity': self.severity or 'medium',
            'title': self.title,
            'description': self.description,
            'is_reviewed': bool(self.is_reviewed),
            'reviewed_at': str(self.reviewed_at) if self.reviewed_at else None,
            'follow_ups_count': len(self.follow_ups),
            'created_at': str(self.created_at) if self.created_at else None
        }


class AlertFollowUp(db.Model):
    __tablename__ = 'alert_follow_ups'

    @property
    def instructor(self):
        from backend.models.user import User
        return User.query.get(self.instructor_id)

    @property
    def alert(self):
        return InstructorAlert.query.get(self.alert_id)

    def to_dict(self):
        inst = self.instructor
        return {
            'id': self.id,
            'alert_id': self.alert_id,
            'instructor_id': self.instructor_id,
            'instructor_name': inst.full_name if inst else None,
            'action_taken': self.action_taken,
            'notes': self.notes,
            'outcome': self.outcome or 'pending',
            'created_at': str(self.created_at) if self.created_at else None
        }


class AuditEvent(db.Model):
    __tablename__ = 'audit_events'

    @property
    def user(self):
        if not self.user_id:
            return None
        from backend.models.user import User
        return User.query.get(self.user_id)

    def to_dict(self):
        u = self.user
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': u.username if u else 'System',
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'details': self.details,
            'ip_address': self.ip_address,
            'created_at': str(self.created_at) if self.created_at else None
        }
