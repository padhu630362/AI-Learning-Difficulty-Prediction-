import pytest
import os
import tempfile

import sys

# CRITICAL DATABASE ISOLATION: Prevent test suites from writing to production by default
os.environ['MONGODB_DB_NAME'] = 'edupredict_test_db'
os.environ['TESTING'] = 'True'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.config import Config

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class TestConfig(Config):
    TESTING = True
    DISABLE_MONGO_SYNC = True
    MONGODB_URI = 'mock://test_db'
    MONGODB_DB_NAME = 'edupredict_test_db'
    WTF_CSRF_ENABLED = False
    JWT_SECRET_KEY = 'a-very-long-and-secure-test-jwt-secret-key-32bytes-min'
    UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'test_uploads')
    ARTIFACTS_FOLDER = os.path.join(backend_dir, 'artifacts')
    DATA_FOLDER = os.path.join(backend_dir, 'data')
    SMTP_HOST = None
    SMTP_USER = None
    SMTP_PASSWORD = None

@pytest.fixture(scope='session', autouse=True)
def guard_against_production_db():
    current_db = os.environ.get('MONGODB_DB_NAME')
    if current_db != 'edupredict_test_db':
        raise RuntimeError(f"CRITICAL TEST GUARD: Test suite attempted to run against non-test database: {current_db}. Aborting to protect production data!")

@pytest.fixture(scope='session')
def app():
    app = create_app(TestConfig)
    with app.app_context():
        from backend.ml.predictor import MLPredictor
        MLPredictor.get_instance(artifacts_dir=TestConfig.ARTIFACTS_FOLDER).load_artifacts()
        db.drop_all()
        db.create_all()

        from backend.models.ml_records import ModelVersion
        if not ModelVersion.query.filter_by(version_tag='v1.0.0-production-baseline').first():
            mv = ModelVersion(
                version_tag='v1.0.0-production-baseline',
                algorithm='RandomForestClassifier',
                metrics={'accuracy': 0.88, 'f1_macro': 0.86},
                is_active=True,
                artifacts_path='artifacts/versions/v1.0.0-production-baseline'
            )
            db.session.add(mv)
            db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture(scope='session')
def client(app):
    return app.test_client()

@pytest.fixture(scope='session')
def users(app):
    with app.app_context():
        # Ensure test users exist once per test session
        admin = User.query.filter((User.username == 'test_admin') | (User.email == 'admin@test.com')).first()
        if not admin:
            admin = User(username='test_admin', email='admin@test.com', full_name='Admin User', role='admin')
            db.session.add(admin)
        admin.set_password('AdminPass123!')

        instructor = User.query.filter((User.username == 'test_instructor') | (User.email == 'instructor@test.com')).first()
        if not instructor:
            instructor = User(username='test_instructor', email='instructor@test.com', full_name='Prof. Test', role='instructor')
            db.session.add(instructor)
        instructor.set_password('InstructorPass123!')

        instructor2 = User.query.filter((User.username == 'test_instructor2') | (User.email == 'instructor2@test.com')).first()
        if not instructor2:
            instructor2 = User(username='test_instructor2', email='instructor2@test.com', full_name='Prof. Other', role='instructor')
            db.session.add(instructor2)
        instructor2.set_password('InstructorPass123!')

        student1 = User.query.filter((User.username == 'test_student1') | (User.email == 'student1@test.com')).first()
        if not student1:
            student1 = User(username='test_student1', email='student1@test.com', full_name='Student One', role='student')
            db.session.add(student1)
        student1.set_password('StudentPass123!')

        student2 = User.query.filter((User.username == 'test_student2') | (User.email == 'student2@test.com')).first()
        if not student2:
            student2 = User(username='test_student2', email='student2@test.com', full_name='Student Two', role='student')
            db.session.add(student2)
        student2.set_password('StudentPass123!')

        db.session.commit()

        # Re-query to guarantee IDs are loaded
        admin = User.query.filter((User.username == 'test_admin') | (User.email == 'admin@test.com')).first()
        instructor = User.query.filter((User.username == 'test_instructor') | (User.email == 'instructor@test.com')).first()
        instructor2 = User.query.filter((User.username == 'test_instructor2') | (User.email == 'instructor2@test.com')).first()
        student1 = User.query.filter((User.username == 'test_student1') | (User.email == 'student1@test.com')).first()
        student2 = User.query.filter((User.username == 'test_student2') | (User.email == 'student2@test.com')).first()

        return {
            'admin': {'id': admin.id, 'username': admin.username},
            'instructor': {'id': instructor.id, 'username': instructor.username},
            'instructor2': {'id': instructor2.id, 'username': instructor2.username},
            'student1': {'id': student1.id, 'username': student1.username},
            'student2': {'id': student2.id, 'username': student2.username}
        }

@pytest.fixture(scope='session')
def tokens(client, users):
    def get_token(identifier, password):
        res = client.post('/api/auth/login', json={'identifier': identifier, 'password': password})
        if res.status_code != 200:
            raise ValueError(f"Failed to get token for {identifier}: {res.data}")
        return res.get_json()['token']

    return {
        'admin': get_token(users['admin']['username'], 'AdminPass123!'),
        'instructor': get_token(users['instructor']['username'], 'InstructorPass123!'),
        'instructor2': get_token(users['instructor2']['username'], 'InstructorPass123!'),
        'student1': get_token(users['student1']['username'], 'StudentPass123!'),
        'student2': get_token(users['student2']['username'], 'StudentPass123!')
    }
