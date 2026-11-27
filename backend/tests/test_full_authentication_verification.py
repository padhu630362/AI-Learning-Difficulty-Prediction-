import pytest
import time
import jwt
from datetime import datetime, timedelta
from unittest.mock import patch

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User, PasswordResetOtp
from backend.database.mongo import MongoManager
from backend.services.email_service import get_dev_mailbox, clear_dev_mailbox
from backend.tests.conftest import TestConfig


@pytest.fixture(scope='module')
def app():
    app = create_app(TestConfig)
    app.config['TESTING'] = True
    return app


@pytest.fixture(scope='module')
def client(app):
    return app.test_client()


@pytest.fixture(scope='module')
def mdb():
    manager = MongoManager.get_instance()
    assert manager.connect(), "Must connect to MongoDB Atlas"
    return manager.db


class TestCompleteAuthenticationVerification:
    """
    Comprehensive verification suite for EduPredict AI authentication workflows:
    - Student registration and login
    - Instructor login
    - Google Sign-In security & role constraints
    - Forgot-password OTP flow & password reset
    - Logout flow
    - Page refresh while authenticated (auth/me)
    - Protected routes and role-based permissions
    - Invalid and expired JWT handling
    - MongoDB Atlas user persistence & fallback
    """

    # 1. Student Registration and Login
    def test_01_student_registration_and_login_persists_in_atlas(self, client, mdb):
        unique_suffix = int(time.time())
        username = f"verify_student_{unique_suffix}"
        email = f"student_{unique_suffix}@university.edu"
        password = "StudentSecurePass2026!"

        # Register
        reg_res = client.post('/api/auth/register', json={
            'username': username,
            'email': email,
            'password': password,
            'full_name': 'Verified Student Test',
            'role': 'student'
        })
        assert reg_res.status_code == 201
        reg_data = reg_res.get_json()
        assert reg_data['user']['role'] == 'student'
        assert reg_data['user']['email'] == email

        # Login
        login_res = client.post('/api/auth/login', json={
            'identifier': username,
            'password': password
        })
        assert login_res.status_code == 200
        login_data = login_res.get_json()
        assert 'token' in login_data
        token = login_data['token']

        # Verify decoded JWT payload
        payload = jwt.decode(token, options={"verify_signature": False})
        assert payload['username'] == username
        assert payload['role'] == 'student'
        assert 'user_id' in payload
        assert 'sub' in payload

        # Verify Atlas persistence
        atlas_user = mdb.users.find_one({'username': username})
        assert atlas_user is not None, "Student must be persisted in MongoDB Atlas"
        assert atlas_user['email'] == email
        assert atlas_user['role'] == 'student'

    # 2. Instructor Login
    def test_02_instructor_registration_login_and_alerts_access(self, client, mdb):
        unique_suffix = int(time.time())
        username = f"verify_inst_{unique_suffix}"
        email = f"inst_{unique_suffix}@university.edu"
        password = "InstructorPass2026!"

        # Register Instructor
        reg_res = client.post('/api/auth/register', json={
            'username': username,
            'email': email,
            'password': password,
            'full_name': 'Verified Instructor Test',
            'role': 'instructor'
        })
        assert reg_res.status_code == 201

        # Login
        login_res = client.post('/api/auth/login', json={
            'identifier': email,
            'password': password
        })
        assert login_res.status_code == 200
        inst_token = login_res.get_json()['token']

        # Verify instructor has access to instructor alerts route
        alerts_res = client.get('/api/alerts', headers={'Authorization': f'Bearer {inst_token}'})
        assert alerts_res.status_code == 200

        # Verify Atlas persistence
        atlas_user = mdb.users.find_one({'username': username})
        assert atlas_user is not None
        assert atlas_user['role'] == 'instructor'

    # 3. Google Sign-In Security Verification
    def test_03_google_signin_validation_and_admin_prevention(self, client, app, mdb):
        # 3a. Missing token rejected
        res_missing = client.post('/api/auth/google', json={})
        assert res_missing.status_code == 400

        # 3b. Invalid/forged Google token cryptographically rejected
        res_fake = client.post('/api/auth/google', json={'credential': 'fake-tampered-id-token'})
        assert res_fake.status_code == 401
        assert 'expired' in res_fake.get_json()['error'].lower() or 'invalid' in res_fake.get_json()['error'].lower()

        # 3c. Unverified email rejected
        mock_unverified = {
            'sub': 'google-uid-unverified-1',
            'email': 'unverified@gmail.com',
            'name': 'Unverified User',
            'email_verified': False,
            'iss': 'accounts.google.com'
        }
        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_unverified):
            res_unver = client.post('/api/auth/google', json={'credential': 'valid-fake-token'})
            assert res_unver.status_code == 403

        # 3d. Role restriction: Cannot register as admin via Google Sign-In
        mock_admin_attempt = {
            'sub': 'google-uid-admin-attacker',
            'email': 'attacker_admin@gmail.com',
            'name': 'Attacker Admin',
            'email_verified': True,
            'iss': 'https://accounts.google.com'
        }
        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_admin_attempt):
            res_admin_block = client.post('/api/auth/google', json={
                'credential': 'valid-fake-token',
                'role': 'admin'
            })
            assert res_admin_block.status_code == 200
            user_data = res_admin_block.get_json()['user']
            assert user_data['role'] == 'student', "Google sign-in must strictly reject admin creation and default to student"

            # Check Atlas persistence with google_id
            atlas_user = mdb.users.find_one({'google_id': 'google-uid-admin-attacker'})
            assert atlas_user is not None
            assert atlas_user['role'] == 'student'

    # 4. Forgot-Password OTP and Password Reset
    def test_04_forgot_password_otp_and_password_reset(self, client, app):
        clear_dev_mailbox()
        orig_smtp = app.config.get('SMTP_HOST')
        app.config['SMTP_HOST'] = None  # Route to test mailbox

        try:
            unique_suffix = int(time.time())
            username = f"otp_user_{unique_suffix}"
            email = f"otp_{unique_suffix}@student.edu"
            orig_pass = "OriginalPass2026!"
            new_pass = "UpdatedPass2026!New"

            # Register user
            client.post('/api/auth/register', json={
                'username': username,
                'email': email,
                'password': orig_pass,
                'full_name': 'OTP Test Student',
                'role': 'student'
            })

            # Request OTP
            req_res = client.post('/api/auth/forgot-password', json={'email': email})
            assert req_res.status_code == 200

            # Verify rate-limiting resend cooldown
            req_res_rapid = client.post('/api/auth/forgot-password', json={'email': email})
            assert req_res_rapid.status_code == 429

            # Retrieve OTP from dev mailbox
            inbox = get_dev_mailbox()
            assert len(inbox) >= 1
            otp_code = inbox[-1]['otp']
            assert len(otp_code) == 6

            # Try invalid OTP
            verify_fail = client.post('/api/auth/verify-otp', json={'email': email, 'otp': '000000'})
            assert verify_fail.status_code == 400

            # Try valid OTP
            verify_ok = client.post('/api/auth/verify-otp', json={'email': email, 'otp': otp_code})
            assert verify_ok.status_code == 200
            assert verify_ok.get_json()['verified'] is True

            # Reset password
            reset_res = client.post('/api/auth/reset-password', json={
                'email': email,
                'otp': otp_code,
                'new_password': new_pass
            })
            assert reset_res.status_code == 200

            # Old password must now fail
            old_login = client.post('/api/auth/login', json={'identifier': email, 'password': orig_pass})
            assert old_login.status_code == 401

            # New password must succeed
            new_login = client.post('/api/auth/login', json={'identifier': email, 'password': new_pass})
            assert new_login.status_code == 200
            assert 'token' in new_login.get_json()
        finally:
            app.config['SMTP_HOST'] = orig_smtp

    # 5. Logout Flow
    def test_05_logout_flow(self, client):
        login_res = client.post('/api/auth/login', json={
            'identifier': 'admin',
            'password': 'AdminPass123!'
        })
        assert login_res.status_code == 200
        token = login_res.get_json()['token']

        # Call logout endpoint
        logout_res = client.post('/api/auth/logout', headers={'Authorization': f'Bearer {token}'})
        assert logout_res.status_code == 200
        assert 'logged out' in logout_res.get_json()['message'].lower()

    # 6. Page Refresh while Authenticated (GET /api/auth/me)
    def test_06_page_refresh_auth_me_preserves_session(self, client):
        login_res = client.post('/api/auth/login', json={
            'identifier': 'admin',
            'password': 'AdminPass123!'
        })
        token = login_res.get_json()['token']

        # Simulates page reload where frontend calls /api/auth/me
        me_res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
        assert me_res.status_code == 200
        user_info = me_res.get_json()['user']
        assert user_info['username'] == 'admin'
        assert user_info['role'] == 'admin'

    # 7. Protected Routes and Role Permissions
    def test_07_protected_routes_and_role_permissions(self, client):
        # Register a dedicated student for test isolation
        unique_suffix = int(time.time())
        stu_user = f"route_student_{unique_suffix}"
        stu_email = f"route_student_{unique_suffix}@student.edu"
        client.post('/api/auth/register', json={
            'username': stu_user,
            'email': stu_email,
            'password': 'PassSecure2026!',
            'full_name': 'Route Student Test',
            'role': 'student'
        })

        student_login = client.post('/api/auth/login', json={
            'identifier': stu_user,
            'password': 'PassSecure2026!'
        })
        assert student_login.status_code == 200
        student_token = student_login.get_json()['token']

        # Student accessing student route -> 200
        student_progress = client.get('/api/progress/my-progress', headers={'Authorization': f'Bearer {student_token}'})
        assert student_progress.status_code == 200

        # Student accessing admin route -> 403 Forbidden
        admin_forbidden = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {student_token}'})
        assert admin_forbidden.status_code == 403

        # Admin login
        admin_login = client.post('/api/auth/login', json={
            'identifier': 'admin',
            'password': 'AdminPass123!'
        })
        assert admin_login.status_code == 200
        admin_token = admin_login.get_json()['token']

        # Admin accessing admin route -> 200
        admin_ok = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {admin_token}'})
        assert admin_ok.status_code == 200

    # 8. Invalid and Expired JWT Handling
    def test_08_invalid_and_expired_jwt_handling(self, client, app):
        # Missing header
        no_header = client.get('/api/auth/me')
        assert no_header.status_code == 401
        assert 'missing' in no_header.get_json()['error'].lower()

        # Malformed header
        bad_format = client.get('/api/auth/me', headers={'Authorization': 'Token xyz'})
        assert bad_format.status_code == 401

        # Tampered JWT signature
        tampered_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIn0.invalidSignature123"
        tampered_res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {tampered_token}'})
        assert tampered_res.status_code == 401
        assert 'invalid' in tampered_res.get_json()['error'].lower()

        # Expired JWT (exp in the past)
        expired_payload = {
            'sub': '1',
            'username': 'admin',
            'role': 'admin',
            'exp': datetime.utcnow() - timedelta(hours=2),
            'iat': datetime.utcnow() - timedelta(hours=3)
        }
        expired_token = jwt.encode(expired_payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        expired_res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {expired_token}'})
        assert expired_res.status_code == 401
        assert 'expired' in expired_res.get_json()['error'].lower()
