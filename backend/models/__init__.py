from backend.models.user import User, PasswordResetOtp, UserSession
from backend.models.academic import (
    Subject, Topic, Assessment, StudentAssessmentResult, TopicMaterial,
    StudentInstructorAssignment, is_instructor_authorized_for_student,
    get_instructor_assigned_student_ids, is_instructor_authorized_for_subject,
    PracticeQuizSession, PracticeQuizAttempt
)
from backend.models.ml_records import (
    PredictionRecord, ModelVersion, DatasetRecord,
    ShadowAuditRecord, OutlierTelemetryRecord, SystemSetting
)
from backend.models.support import StudyRecommendation, InstructorAlert, AlertFollowUp, AuditEvent
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage, Notification

__all__ = [
    'User',
    'UserSession',
    'PasswordResetOtp',
    'Subject',
    'Topic',
    'Assessment',
    'StudentAssessmentResult',
    'TopicMaterial',
    'StudentInstructorAssignment',
    'is_instructor_authorized_for_student',
    'get_instructor_assigned_student_ids',
    'is_instructor_authorized_for_subject',
    'PredictionRecord',
    'ModelVersion',
    'DatasetRecord',
    'ShadowAuditRecord',
    'OutlierTelemetryRecord',
    'SystemSetting',
    'StudyRecommendation',
    'InstructorAlert',
    'AlertFollowUp',
    'AuditEvent',
    'Conversation',
    'ConversationParticipant',
    'ChatMessage',
    'Notification',
    'PracticeQuizSession',
    'PracticeQuizAttempt'
]

