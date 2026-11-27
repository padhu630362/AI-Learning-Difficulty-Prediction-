import pytest
import os
from werkzeug.security import check_password_hash
from backend.database.mongo import MongoManager
from backend.app import create_app

LOCAL_MONGO_URI = os.environ.get('MONGODB_URI') or 'mongodb://127.0.0.1:27017'
TEST_DB_NAME = 'edupredict_db'

@pytest.fixture(scope='module')
def mongo_manager():
    manager = MongoManager(uri=LOCAL_MONGO_URI, db_name=TEST_DB_NAME)
    connected = manager.connect()
    if not connected:
        pytest.skip(f"MongoDB not reachable at {LOCAL_MONGO_URI}")
    return manager

@pytest.fixture(scope='module')
def app():
    from backend.tests.conftest import TestConfig
    app = create_app(TestConfig)
    app.config['TESTING'] = True
    app.config['MONGODB_URI'] = LOCAL_MONGO_URI
    app.config['MONGODB_DB_NAME'] = TEST_DB_NAME
    return app

@pytest.fixture(scope='module')
def client(app):
    return app.test_client()

class TestMongoConnectivity:
    def test_mongo_genuine_ping(self, mongo_manager):
        ping_res = mongo_manager.ping()
        assert ping_res['healthy'] is True
        assert 'latency_ms' in ping_res
        assert ping_res['latency_ms'] >= 0.0

    def test_mongo_indexes_present(self, mongo_manager):
        db = mongo_manager.db
        user_indexes = [idx['name'] for idx in db.users.list_indexes()]
        assert 'id_1' in user_indexes
        assert 'username_1' in user_indexes
        assert 'email_1' in user_indexes

class TestMigratedDataFidelity:
    def test_users_preserved_with_password_hash(self, mongo_manager):
        db = mongo_manager.db
        assert db.users.count_documents({}) >= 8

        admin = db.users.find_one({'username': 'admin'})
        assert admin is not None
        assert admin['role'] == 'admin'
        assert admin['email'] == 'admin@university.edu'
        assert admin['password_hash'].startswith('scrypt:') or admin['password_hash'].startswith('pbkdf2:')

        # Verify password hash format and integrity
        assert len(admin['password_hash']) > 30
        assert any(admin['password_hash'].startswith(p) for p in ['scrypt:', 'pbkdf2:', 'argon2:'])

    def test_academic_and_models_migrated(self, mongo_manager):
        db = mongo_manager.db
        assert db.subjects.count_documents({}) >= 2
        assert db.topics.count_documents({}) >= 7
        assert db.assessments.count_documents({}) >= 6
        assert db.student_assessment_results.count_documents({}) >= 17
        assert db.prediction_records.count_documents({}) >= 12
        assert db.study_recommendations.count_documents({}) >= 14
        assert db.model_versions.count_documents({}) >= 4

        # Active baseline model check
        active_model = db.model_versions.find_one({'version_tag': 'v1.0.0-production-baseline'})
        assert active_model is not None
        assert active_model['is_active'] in (1, True)
        assert active_model['accuracy'] == pytest.approx(0.9383, rel=1e-3)

class TestDatabaseStatusRoute:
    def test_database_status_reports_mongodb(self, client):
        response = client.get('/api/database/status')
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert data['database'] == 'connected'
        assert data['engine'] == 'mongodb'
        assert 'metrics' in data
        assert data['metrics']['users_count'] >= 8
        assert data['metrics']['models_registered'] >= 4
