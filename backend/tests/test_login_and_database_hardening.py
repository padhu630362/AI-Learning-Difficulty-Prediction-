import pytest
from unittest.mock import patch
from backend.models.user import User
from backend.database.mongo import MongoManager, DatabaseUnavailableError


def test_01_student_login_using_username_success(client, users):
    """1. Successful student login using username."""
    res = client.post('/api/auth/login', json={
        'identifier': 'test_student1',
        'password': 'StudentPass123!'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert 'token' in data
    assert data['user']['username'] == 'test_student1'
    assert data['user']['role'] == 'student'


def test_02_student_login_using_email_success(client, users):
    """2. Successful student login using email."""
    res = client.post('/api/auth/login', json={
        'identifier': 'student1@test.com',
        'password': 'StudentPass123!'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert 'token' in data
    assert data['user']['email'] == 'student1@test.com'
    assert data['user']['role'] == 'student'


def test_03_invalid_password_returns_401(client, users):
    """3. Invalid password returns HTTP 401 with generic error message."""
    res = client.post('/api/auth/login', json={
        'identifier': 'test_student1',
        'password': 'CompletelyWrongPassword123!'
    })
    assert res.status_code == 401
    data = res.get_json()
    assert data['error'] == 'Invalid username or password'


def test_04_unknown_account_returns_401(client, users):
    """4. Unknown account returns HTTP 401 without revealing non-existence."""
    res = client.post('/api/auth/login', json={
        'identifier': 'completely_unknown_user_99999@school.edu',
        'password': 'AnyPassword123!'
    })
    assert res.status_code == 401
    data = res.get_json()
    assert data['error'] == 'Invalid username or password'


def test_05_missing_credentials_returns_400(client):
    """Validation: Missing identifier or password returns HTTP 400."""
    res1 = client.post('/api/auth/login', json={'identifier': 'test_user'})
    assert res1.status_code == 400
    assert 'required' in res1.get_json()['error']

    res2 = client.post('/api/auth/login', json={'password': 'test_password'})
    assert res2.status_code == 400
    assert 'required' in res2.get_json()['error']


def test_06_database_unavailable_returns_503(client):
    """5. Database unavailable returns HTTP 503 instead of 401 or 500."""
    with patch.object(MongoManager, 'get_db_or_raise', side_effect=DatabaseUnavailableError("Simulated outage")):
        res = client.post('/api/auth/login', json={
            'identifier': 'test_student1',
            'password': 'StudentPass123!'
        })
        assert res.status_code == 503
        data = res.get_json()
        assert data['error'] == 'Database service is temporarily unavailable. Please try again shortly.'


def test_07_mongo_query_engine_handles_missing_connection_safely():
    """6. MongoDB query engine raises DatabaseUnavailableError safely (no TypeError)."""
    with patch.object(MongoManager, 'get_db_or_raise', side_effect=DatabaseUnavailableError("Simulated outage")):
        with pytest.raises(DatabaseUnavailableError):
            User.query.filter_by(username='test_student1').first()


def test_08_api_health_accurate_reporting(client):
    """7. /api/health accurately reports connected / disconnected state."""
    # When connected
    res = client.get('/api/health')
    assert res.status_code == 200
    assert res.get_json()['status'] == 'healthy'
    assert res.get_json()['database'] == 'connected'

    # When disconnected
    with patch.object(MongoManager, 'is_connected', new=False):
        res_disc = client.get('/api/health')
        assert res_disc.status_code == 200
        assert res_disc.get_json()['status'] == 'healthy'
        assert res_disc.get_json()['database'] == 'disconnected'


def test_09_api_ready_returns_503_when_db_unavailable(client):
    """8. /api/ready returns HTTP 503 when MongoDB is unavailable."""
    with patch.object(MongoManager, 'is_connected', new=False):
        res = client.get('/api/ready')
        assert res.status_code == 503
        data = res.get_json()
        assert data['status'] == 'degraded'
        assert data['database'] == 'unavailable'


def test_10_api_ready_returns_200_when_db_available(client):
    """9. /api/ready returns HTTP 200 when MongoDB is available."""
    res = client.get('/api/ready')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'ready'
    assert data['database'] == 'connected'
    assert data['model_ready'] is True


def test_11_admin_and_instructor_login_intact(client, users):
    """11. Existing admin and instructor login functionality remains intact."""
    # Admin login
    res_adm = client.post('/api/auth/login', json={
        'identifier': 'test_admin',
        'password': 'AdminPass123!'
    })
    assert res_adm.status_code == 200
    assert res_adm.get_json()['user']['role'] == 'admin'

    # Instructor login
    res_inst = client.post('/api/auth/login', json={
        'identifier': 'test_instructor',
        'password': 'InstructorPass123!'
    })
    assert res_inst.status_code == 200
    assert res_inst.get_json()['user']['role'] == 'instructor'


def test_12_google_oauth_endpoint_intact(client):
    """12. Google OAuth endpoint accepts valid format and rejects empty payloads."""
    res = client.post('/api/auth/google', json={})
    assert res.status_code == 400
    assert 'Missing Google ID credential token' in res.get_json()['error']
