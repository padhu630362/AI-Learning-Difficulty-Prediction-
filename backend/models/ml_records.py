from datetime import datetime
from backend.extensions import db

class PredictionRecord(db.Model):
    __tablename__ = 'prediction_records'

    @property
    def student(self):
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def subject(self):
        from backend.models.academic import Subject
        return Subject.query.get(self.subject_id)

    @property
    def topic(self):
        from backend.models.academic import Topic
        return Topic.query.get(self.topic_id)

    @property
    def recommendations(self):
        from backend.models.support import StudyRecommendation
        return StudyRecommendation.query.filter_by(prediction_id=self.id).all()

    def to_dict(self):
        s = self.student
        sub = self.subject
        top = self.topic
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': s.full_name if s else None,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'predicted_difficulty': self.predicted_difficulty,
            'difficulty_score': round(float(self.difficulty_score or 0.0), 4),
            'probability_low': round(float(self.probability_low or 0.0), 4),
            'probability_moderate': round(float(self.probability_moderate or 0.0), 4),
            'probability_high': round(float(self.probability_high or 0.0), 4),
            'contributing_factors': self.contributing_factors or {},
            'model_version': self.model_version or 'v1.0.0-production-baseline',
            'created_at': str(self.created_at) if self.created_at else None
        }


class ModelVersion(db.Model):
    __tablename__ = 'model_versions'

    def to_dict(self):
        return {
            'id': self.id,
            'version_tag': self.version_tag,
            'model_name': self.model_name,
            'algorithm': self.algorithm,
            'accuracy': round(float(self.accuracy or 0.0), 4),
            'precision_macro': round(float(self.precision_macro or 0.0), 4),
            'recall_macro': round(float(self.recall_macro or 0.0), 4),
            'f1_macro': round(float(self.f1_macro or 0.0), 4),
            'f1_weighted': round(float(self.f1_weighted), 4) if self.f1_weighted else None,
            'confusion_matrix': self.confusion_matrix,
            'classification_report': self.classification_report,
            'feature_importances': self.feature_importances,
            'parameters': self.parameters,
            'training_sample_count': int(self.training_sample_count or 0),
            'is_active': bool(self.is_active),
            'created_at': str(self.created_at) if self.created_at else None
        }


class DatasetRecord(db.Model):
    __tablename__ = 'dataset_records'

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'original_name': self.original_name,
            'row_count': int(self.row_count or 0),
            'column_count': int(self.column_count or 0),
            'columns_list': self.columns_list,
            'validation_status': self.validation_status or 'valid',
            'validation_details': self.validation_details,
            'is_active_training_set': bool(self.is_active_training_set),
            'uploaded_by': self.uploaded_by,
            'created_at': str(self.created_at) if self.created_at else None
        }


class ShadowAuditRecord(db.Model):
    __tablename__ = 'shadow_audit_records'

    @property
    def student(self):
        from backend.models.user import User
        return User.query.get(self.student_id)

    @property
    def subject(self):
        from backend.models.academic import Subject
        return Subject.query.get(self.subject_id)

    @property
    def topic(self):
        from backend.models.academic import Topic
        return Topic.query.get(self.topic_id)

    @property
    def reviewer(self):
        from backend.models.user import User
        return User.query.get(self.reviewed_by) if self.reviewed_by else None

    def to_dict(self):
        s = self.student
        sub = self.subject
        top = self.topic
        rev = self.reviewer
        return {
            'id': self.id,
            'production_record_id': self.production_record_id,
            'student_id': self.student_id,
            'student_name': s.full_name if s else None,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'production_model_version': self.production_model_version,
            'production_prediction': self.production_prediction,
            'candidate_model_version': self.candidate_model_version,
            'candidate_prediction': self.candidate_prediction,
            'candidate_difficulty_score': round(float(self.candidate_difficulty_score), 4) if self.candidate_difficulty_score is not None else None,
            'candidate_probabilities': {
                'low': round(float(self.candidate_prob_low or 0.0), 4),
                'moderate': round(float(self.candidate_prob_moderate or 0.0), 4),
                'high': round(float(self.candidate_prob_high or 0.0), 4)
            },
            'disagreement': bool(self.disagreement),
            'execution_status': self.execution_status or 'success',
            'error_message': self.error_message,
            'latency_ms': round(float(self.latency_ms), 2) if self.latency_ms is not None else None,
            'label': self.label or 'Pilot Estimate — Requires Instructor Review',
            'review_decision': self.review_decision,
            'review_notes': self.review_notes,
            'reviewed_by': self.reviewed_by,
            'reviewer_name': rev.full_name if rev else None,
            'reviewed_at': str(self.reviewed_at) if self.reviewed_at else None,
            'created_at': str(self.created_at) if self.created_at else None
        }


class OutlierTelemetryRecord(db.Model):
    __tablename__ = 'outlier_telemetry_records'

    @property
    def subject(self):
        from backend.models.academic import Subject
        return Subject.query.get(self.subject_id) if self.subject_id else None

    @property
    def topic(self):
        from backend.models.academic import Topic
        return Topic.query.get(self.topic_id) if self.topic_id else None

    def to_dict(self):
        sub = self.subject
        top = self.topic
        return {
            'id': self.id,
            'student_pseudo_id': self.student_pseudo_id,
            'subject_id': self.subject_id,
            'subject_name': sub.name if sub else None,
            'topic_id': self.topic_id,
            'topic_name': top.name if top else None,
            'feature_name': self.feature_name,
            'raw_value': round(float(self.raw_value or 0.0), 2),
            'clamped_value': round(float(self.clamped_value or 0.0), 2),
            'threshold_description': self.threshold_description,
            'context': self.context or 'feature_generation',
            'flag_type': self.flag_type or 'upper_bound_clamped',
            'created_at': str(self.created_at) if self.created_at else None
        }


class SystemSetting(db.Model):
    __tablename__ = 'system_settings'

    def to_dict(self):
        return {
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'updated_at': str(self.updated_at) if self.updated_at else None,
            'updated_by': self.updated_by
        }
