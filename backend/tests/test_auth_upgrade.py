import pytest
from unittest.mock import patch, MagicMock
from backend.models.user import User, PasswordResetOtp
from backend.services.email_service import get_dev_mailbox, clear_dev_mailbox
from backend.extensions import db


class TestGoogleAuthentication:
    """Test suite for Google Identity Services server-side verification."""

    def test_google_auth_new_user_success(self, client, app):
        """Verify successful Google auth for a new user creates account and returns JWT."""
        mock_payload = {
            'sub': 'google-test-sub-1001',
            'email': 'new_google_student@university.edu',
            'name': 'Google Learner',
            'email_verified': True
        }

        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_payload):
            res = client.post('/api/auth/google', json={'credential': 'valid-fake-google-token'})
            assert res.status_code == 200
            data = res.get_json()
            assert 'token' in data
            assert data['user']['email'] == 'new_google_student@university.edu'
            assert data['user']['role'] == 'student'
            assert data['user']['has_google_linked'] is True

            with app.app_context():
                user = User.query.filter_by(google_id='google-test-sub-1001').first()
                assert user is not None
                assert user.role == 'student'

    def test_google_auth_role_security_cannot_be_admin(self, client, app):
        """Security: Google sign-in must NEVER grant admin role even if requested in payload."""
        mock_payload = {
            'sub': 'google-test-sub-hacker',
            'email': 'hacker@university.edu',
            'name': 'Aspiring Admin',
            'email_verified': True
        }

        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_payload):
            res = client.post('/api/auth/google', json={
                'credential': 'valid-fake-google-token',
                'role': 'admin'
            })
            assert res.status_code == 200
            data = res.get_json()
            # Must default to student, NEVER admin
            assert data['user']['role'] == 'student'

    def test_google_auth_account_linking(self, client, app, users):
        """Verify existing password user can link their Google account on first Google login."""
        existing_email = 'student1@test.com'
        mock_payload = {
            'sub': 'google-sub-linked-student-1',
            'email': existing_email,
            'name': 'Student One Google',
            'email_verified': True
        }

        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_payload):
            res = client.post('/api/auth/google', json={'credential': 'valid-fake-google-token'})
            assert res.status_code == 200
            data = res.get_json()
            assert data['user']['email'] == existing_email
            assert data['user']['has_google_linked'] is True

            with app.app_context():
                user = User.query.filter_by(email=existing_email).first()
                assert user.google_id == 'google-sub-linked-student-1'
                # Ensure existing password hash is intact and still valid
                assert user.check_password('StudentPass123!') is True

    def test_google_auth_invalid_token(self, client, app):
        """Verify 401 is returned when Google token verification fails."""
        with patch('google.oauth2.id_token.verify_oauth2_token', side_effect=ValueError("Token expired")):
            res = client.post('/api/auth/google', json={'credential': 'expired-token'})
            assert res.status_code == 401
            data = res.get_json()
            assert 'error' in data
            assert 'expired' in data['error'].lower() or 'invalid' in data['error'].lower()

    def test_google_auth_unverified_email_blocked(self, client, app):
        """Security: Accounts with unverified Google emails must be rejected."""
        mock_payload = {
            'sub': 'google-unverified-101',
            'email': 'suspicious@fake.com',
            'name': 'Unverified User',
            'email_verified': False
        }

        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_payload):
            res = client.post('/api/auth/google', json={'credential': 'unverified-token'})
            assert res.status_code == 403
            data = res.get_json()
            assert 'unverified' in data['error'].lower()


class TestForgotPasswordAndOtpWorkflow:
    """Test suite for Forgot Password OTP generation, hashing, rate-limiting, and password reset."""

    @pytest.fixture(autouse=True)
    def clean_otps(self, app):
        with app.app_context():
            PasswordResetOtp.query.delete()
            db.session.commit()
        clear_dev_mailbox()

    def test_forgot_password_generates_salted_hash_otp(self, client, app, users):
        """Verify OTP is generated, delivered, and stored securely as a salted SHA-256 hash."""
        email = 'student1@test.com'
        res = client.post('/api/auth/forgot-password', json={'email': email})
        assert res.status_code == 200
        data = res.get_json()
        assert data['success'] is True

        # Check dev mailbox for simulated delivery
        inbox = get_dev_mailbox()
        assert len(inbox) >= 1
        msg = inbox[-1]
        assert msg['recipient'] == email
        otp_code = msg['otp']
        assert len(otp_code) == 6
        assert otp_code.isdigit()

        # Check database record: must NOT contain plain OTP
        with app.app_context():
            otp_record = PasswordResetOtp.query.filter_by(email=email, is_used=False).first()
            assert otp_record is not None
            assert otp_record.otp_hash != otp_code
            assert len(otp_record.otp_hash) == 64  # SHA-256 hex length
            assert len(otp_record.salt) == 32  # 16 bytes hex length
            assert otp_record.attempts_count == 0
            assert otp_record.max_attempts == 5

    def test_forgot_password_generic_response_for_nonexistent_email(self, client, app):
        """Privacy preservation: Unknown emails return identical generic success message."""
        res = client.post('/api/auth/forgot-password', json={'email': 'unknown_person@nowhere.edu'})
        assert res.status_code == 200
        data = res.get_json()
        assert data['success'] is True
        assert 'verification code' in data['message'].lower()

        # Database should have no OTP created for unknown email
        with app.app_context():
            assert PasswordResetOtp.query.filter_by(email='unknown_person@nowhere.edu').first() is None

    def test_forgot_password_resend_cooldown_60s(self, client, app, users):
        """Verify 60-second cooldown is enforced between OTP requests."""
        email = 'student1@test.com'
        # First request
        res1 = client.post('/api/auth/forgot-password', json={'email': email})
        assert res1.status_code == 200

        # Rapid second request within 60s
        res2 = client.post('/api/auth/forgot-password', json={'email': email})
        assert res2.status_code == 429
        assert 'wait' in res2.get_json()['error'].lower()

    def test_verify_otp_valid_and_invalid(self, client, app, users):
        """Verify OTP verification endpoint properly checks salted hashes and tracks attempts."""
        email = 'student2@test.com'
        # Generate OTP
        res = client.post('/api/auth/forgot-password', json={'email': email})
        assert res.status_code == 200
        otp_code = get_dev_mailbox()[-1]['otp']

        # Try invalid code
        res_fail = client.post('/api/auth/verify-otp', json={'email': email, 'otp': '000000'})
        assert res_fail.status_code == 400
        assert 'incorrect' in res_fail.get_json()['error'].lower()

        with app.app_context():
            rec = PasswordResetOtp.query.filter_by(email=email, is_used=False).first()
            assert rec.attempts_count == 1

        # Try valid code
        res_ok = client.post('/api/auth/verify-otp', json={'email': email, 'otp': otp_code})
        assert res_ok.status_code == 200
        assert res_ok.get_json()['verified'] is True

    def test_verify_otp_max_5_attempts_invalidation(self, client, app, users):
        """Verify OTP is invalidated after 5 consecutive incorrect attempts."""
        email = 'instructor@test.com'
        client.post('/api/auth/forgot-password', json={'email': email})
        valid_otp = get_dev_mailbox()[-1]['otp']

        # Perform 5 wrong attempts
        for attempt in range(1, 6):
            res = client.post('/api/auth/verify-otp', json={'email': email, 'otp': '999999'})
            assert res.status_code == 400

        # 6th attempt even with correct code should fail because OTP was invalidated
        res_after = client.post('/api/auth/verify-otp', json={'email': email, 'otp': valid_otp})
        assert res_after.status_code == 400
        assert 'expired' in res_after.get_json()['error'].lower() or 'exceeded' in res_after.get_json()['error'].lower()

    def test_reset_password_updates_hash_and_invalidates_otp(self, client, app, users):
        """Verify password reset updates user password in DB and invalidates the OTP."""
        email = 'student1@test.com'
        new_pass = 'SuperSecureNewPass2026!'

        # 1. Request OTP
        client.post('/api/auth/forgot-password', json={'email': email})
        otp_code = get_dev_mailbox()[-1]['otp']

        # 2. Reset password
        res = client.post('/api/auth/reset-password', json={
            'email': email,
            'otp': otp_code,
            'new_password': new_pass
        })
        assert res.status_code == 200
        assert res.get_json()['success'] is True

        # 3. Old password must fail
        login_old = client.post('/api/auth/login', json={'identifier': email, 'password': 'StudentPass123!'})
        assert login_old.status_code == 401

        # 4. New password must succeed
        login_new = client.post('/api/auth/login', json={'identifier': email, 'password': new_pass})
        assert login_new.status_code == 200
        assert 'token' in login_new.get_json()

        # 5. OTP must be marked used and cannot be reused
        with app.app_context():
            rec = PasswordResetOtp.query.filter_by(email=email).order_by(PasswordResetOtp.created_at.desc()).first()
            assert rec.is_used is True

        res_reuse = client.post('/api/auth/reset-password', json={
            'email': email,
            'otp': otp_code,
            'new_password': 'AnotherPassword123!'
        })
        assert res_reuse.status_code == 400

    def test_smtp_delivery_failure_rollbacks_and_errors(self, client, app, monkeypatch):
        """Verify that when SMTP is configured and fails, endpoint returns 503 and rolls back."""
        email = 'student1@test.com'
        app.config['SMTP_HOST'] = 'smtp.example-institution.edu'

        with patch('backend.routes.auth.send_password_reset_otp_email', return_value=(False, "Connection timeout")):
            res = client.post('/api/auth/forgot-password', json={'email': email})
            assert res.status_code == 503
            assert 'mail server connection issue' in res.get_json()['error'].lower()

        # Clean up config
        app.config['SMTP_HOST'] = None
