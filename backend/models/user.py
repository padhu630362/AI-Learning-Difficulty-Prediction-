from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from backend.extensions import db

class User(db.Model):
    __tablename__ = 'users'

    @property
    def is_active(self):
        val = self._doc.get('is_active')
        if val is None:
            return True
        return bool(val)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    @property
    def taught_subjects(self):
        from backend.models.academic import Subject
        return Subject.query.filter_by(instructor_id=self.id).all()

    @property
    def enrolled_subjects(self):
        from backend.models.academic import Subject
        return Subject.query.filter_by(student_id=self.id).all()

    @property
    def assessment_results(self):
        from backend.models.academic import StudentAssessmentResult
        return StudentAssessmentResult.query.filter_by(student_id=self.id).all()

    @property
    def predictions(self):
        from backend.models.ml_records import PredictionRecord
        return PredictionRecord.query.filter_by(student_id=self.id).all()

    @property
    def recommendations(self):
        from backend.models.support import StudyRecommendation
        return StudyRecommendation.query.filter_by(student_id=self.id).all()

    @property
    def student_alerts(self):
        from backend.models.support import InstructorAlert
        return InstructorAlert.query.filter_by(student_id=self.id).all()

    @property
    def managed_alerts(self):
        from backend.models.support import InstructorAlert
        return InstructorAlert.query.filter_by(instructor_id=self.id).all()

    @property
    def active_sessions(self):
        return UserSession.query.filter_by(user_id=self.id, is_active=True).all()

    def to_dict(self, include_sensitive=False):
        doc = getattr(self, '_doc', {}) or {}
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role or 'student',
            'full_name': self.full_name or self.username,
            'institution': doc.get('institution') or getattr(self, 'institution', None) or 'University Institute of Technology',
            'department': doc.get('department') or getattr(self, 'department', None) or 'Computer Science & Engineering',
            'program': doc.get('program') or getattr(self, 'program', None) or 'B.Tech / B.S. in Computer Science',
            'academic_year': doc.get('academic_year') or getattr(self, 'academic_year', None) or 'Year 3 (Junior)',
            'designation': doc.get('designation') or getattr(self, 'designation', None) or ('Assistant Professor' if (self.role == 'instructor') else ''),
            'specialization': doc.get('specialization') or getattr(self, 'specialization', None) or ('Machine Learning & Data Systems' if (self.role == 'instructor') else ''),
            'qualifications': doc.get('qualifications') or getattr(self, 'qualifications', None) or ('Ph.D. / M.Tech in Computer Science' if (self.role == 'instructor') else ''),
            'experience_years': doc.get('experience_years') or getattr(self, 'experience_years', None) or ('6+ Years' if (self.role == 'instructor') else ''),
            'avatar_url': doc.get('avatar_url') or getattr(self, 'avatar_url', None),
            'phone': doc.get('phone') or getattr(self, 'phone', None) or '',
            'bio': doc.get('bio') or getattr(self, 'bio', None) or '',
            'has_google_linked': bool(self.google_id),
            'is_active': bool(self.is_active if self.is_active is not None else True),
            'last_seen': str(doc.get('last_seen')) if doc.get('last_seen') else (str(self.last_seen) if getattr(self, 'last_seen', None) else None),
            'created_at': str(self.created_at) if self.created_at else None
        }
        if include_sensitive:
            data['password_hash'] = self.password_hash
            data['google_id'] = self.google_id
        return data


class UserSession(db.Model):
    __tablename__ = 'user_sessions'

    @property
    def user(self):
        return User.query.get(self.user_id)

    def is_valid(self, inactivity_minutes=30):
        if not getattr(self, 'is_active', True):
            return False, 'Session has been revoked or logged out.'
        now_utc = datetime.now(timezone.utc)
        now_naive = datetime.utcnow()

        # Check refresh token expiry
        exp = getattr(self, 'refresh_token_expiry', None)
        if isinstance(exp, str):
            try:
                exp = datetime.fromisoformat(exp)
            except Exception:
                pass
        if isinstance(exp, datetime):
            current_time = now_utc if getattr(exp, 'tzinfo', None) is not None else now_naive
            if current_time > exp:
                return False, 'Refresh token has expired.'

        # Check inactivity timeout
        last_act = getattr(self, 'last_activity', None)
        if isinstance(last_act, str):
            try:
                last_act = datetime.fromisoformat(last_act)
            except Exception:
                pass
        if isinstance(last_act, datetime) and inactivity_minutes:
            current_time = now_utc if getattr(last_act, 'tzinfo', None) is not None else now_naive
            diff_seconds = (current_time - last_act).total_seconds()
            if diff_seconds > inactivity_minutes * 60:
                return False, 'Session expired due to inactivity.'
        return True, None

    def to_dict(self, is_current=False):
        return {
            'id': self.id,
            'session_id': getattr(self, 'session_id', ''),
            'user_id': self.user_id,
            'device_info': getattr(self, 'device_info', 'Unknown Device'),
            'browser': getattr(self, 'browser', 'Unknown Browser'),
            'os': getattr(self, 'os', 'Unknown OS'),
            'ip_address': getattr(self, 'ip_address', '127.0.0.1'),
            'login_time': str(self.login_time) if getattr(self, 'login_time', None) else None,
            'last_activity': str(self.last_activity) if getattr(self, 'last_activity', None) else None,
            'is_active': bool(getattr(self, 'is_active', True)),
            'is_current': bool(is_current)
        }


class PasswordResetOtp(db.Model):
    __tablename__ = 'password_reset_otps'

    def is_valid(self):
        if self.is_used:
            return False
        if self.attempts_count is not None and self.max_attempts is not None and self.attempts_count >= self.max_attempts:
            return False
        if self.expires_at:
            exp = self.expires_at
            if isinstance(exp, str):
                try:
                    exp = datetime.fromisoformat(exp)
                except Exception:
                    pass
            if isinstance(exp, datetime) and datetime.utcnow() > exp:
                return False
        return True
