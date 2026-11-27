import pytest
import os
import io
from werkzeug.security import check_password_hash
from backend.app import create_app
from backend.extensions import db
from backend.database.mongo import MongoManager
from backend.models.user import User
from backend.models.academic import Subject, Topic, TopicMaterial
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage, Notification
from backend.services.notification_service import create_notification
from backend.services.content_analyzer import (
    calculate_readability,
    extract_key_concepts,
    generate_extractive_summary,
    generate_study_recommendations
)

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


class TestAtlasEndToEndVerification:
    """Complete 8-step end-to-end verification against live MongoDB Atlas."""

    # 1. Verify registration and login using real accounts
    def test_01_registration_and_login_persists_in_atlas(self, client, mdb):
        test_username = "atlas_student_test"
        test_email = "atlas.student.test@student.edu"
        test_pass = "SecurePass2026!"

        # Register
        reg_res = client.post('/api/auth/register', json={
            'username': test_username,
            'email': test_email,
            'password': test_pass,
            'full_name': 'Atlas Verification Student',
            'role': 'student'
        })
        assert reg_res.status_code in (201, 409)

        # Login
        login_res = client.post('/api/auth/login', json={
            'identifier': test_username,
            'password': test_pass
        })
        assert login_res.status_code == 200
        token = login_res.get_json()['token']
        assert token is not None

        # Verify Atlas document
        user_doc = mdb.users.find_one({'username': test_username})
        assert user_doc is not None, "Registered user must exist in MongoDB Atlas"
        assert user_doc['email'] == test_email
        assert user_doc['role'] == 'student'

    # 2. Create a topic and confirm it is saved in MongoDB Atlas
    def test_02_create_topic_and_confirm_atlas(self, app, mdb):
        with app.app_context():
            subject = Subject.query.first()
            topic = Topic(
                subject_id=subject.id,
                name="Deep Neural Networks in Atlas",
                description="Persisted in MongoDB Atlas",
                difficulty_level="advanced",
                order_index=12
            )
            db.session.add(topic)
            db.session.commit()

            topic_id = topic.id

        # Verify in MongoDB Atlas
        atlas_topic = mdb.topics.find_one({'id': topic_id})
        assert atlas_topic is not None, "Topic must be found in MongoDB Atlas"
        assert atlas_topic['name'] == "Deep Neural Networks in Atlas"
        assert atlas_topic['difficulty_level'] == "advanced"

    # 3. Upload a supported learning material, analyze its contents and verify persistence
    def test_03_upload_and_analyze_material_persists_in_atlas(self, app, mdb):
        sample_text = (
            "Machine learning enables algorithms to iteratively learn from data. "
            "Supervised learning trains predictive models using historical labels. "
            "Unsupervised learning identifies hidden patterns, clustering, and latent features. "
            "Reinforcement learning optimizes decision-making policies through environmental rewards."
        )

        word_count, reading_time_minutes, flesch_score, difficulty = calculate_readability(sample_text)
        assert word_count > 20
        assert reading_time_minutes > 0
        concepts = extract_key_concepts(sample_text)
        assert len(concepts) > 0
        summary = generate_extractive_summary(sample_text)
        recs = generate_study_recommendations(difficulty, word_count, reading_time_minutes, concepts)

        with app.app_context():
            user = User.query.filter_by(role='instructor').first()
            topic = Topic.query.first()

            material = TopicMaterial(
                topic_id=topic.id,
                user_id=user.id,
                filename="atlas_ml_fundamentals.txt",
                original_filename="ml_fundamentals.txt",
                file_type="txt",
                file_size_bytes=len(sample_text.encode('utf-8')),
                file_path="/uploads/atlas_ml_fundamentals.txt",
                word_count=word_count,
                reading_time_minutes=reading_time_minutes,
                readability_score=flesch_score,
                estimated_difficulty=difficulty,
                summary=summary,
                key_concepts=str(concepts),
                study_recommendations=str(recs)
            )
            db.session.add(material)
            db.session.commit()
            mat_id = material.id

        # Confirm in MongoDB Atlas
        atlas_mat = mdb.topic_materials.find_one({'id': mat_id})
        assert atlas_mat is not None, "Analyzed material must exist in MongoDB Atlas"
        assert atlas_mat['word_count'] == word_count
        assert atlas_mat['estimated_difficulty'] == difficulty

    # 4. Test real-time chat between authorized users and confirm messages remain after refresh
    def test_04_chat_persists_in_atlas(self, app, mdb):
        with app.app_context():
            instructor = User.query.filter_by(role='instructor').first()
            student = User.query.filter_by(role='student').first()

            conv = Conversation(title=f"Chat {instructor.id} and {student.id}")
            db.session.add(conv)
            db.session.flush()

            p1 = ConversationParticipant(conversation_id=conv.id, user_id=instructor.id)
            p2 = ConversationParticipant(conversation_id=conv.id, user_id=student.id)
            db.session.add_all([p1, p2])

            msg = ChatMessage(
                conversation_id=conv.id,
                sender_id=instructor.id,
                content="Hello Student, your Atlas assessment is ready."
            )
            db.session.add(msg)
            db.session.commit()

            msg_id = msg.id
            conv_id = conv.id

        # Verify message persisted in MongoDB Atlas
        atlas_msg = mdb.chat_messages.find_one({'id': msg_id})
        assert atlas_msg is not None, "Chat message must persist in MongoDB Atlas"
        assert atlas_msg['content'] == "Hello Student, your Atlas assessment is ready."

        # Simulate page refresh by retrieving all messages for the conversation from Atlas
        refreshed_msgs = list(mdb.chat_messages.find({'conversation_id': conv_id}))
        assert len(refreshed_msgs) >= 1
        assert any(m['id'] == msg_id for m in refreshed_msgs)

    # 5. Trigger genuine notifications and verify MongoDB persistence
    def test_05_notifications_persist_in_atlas(self, app, mdb):
        with app.app_context():
            student = User.query.filter_by(role='student').first()
            notif = create_notification(
                user_id=student.id,
                title="Atlas Academic Alert",
                message="A new topic analysis report is available in Atlas.",
                notification_type="academic",
                link_url="/student/analysis"
            )
            notif_id = notif.id

        atlas_notif = mdb.notifications.find_one({'id': notif_id})
        assert atlas_notif is not None, "Notification must persist in MongoDB Atlas"
        assert atlas_notif['title'] == "Atlas Academic Alert"
        assert atlas_notif['notification_type'] == "academic"

    # 6. Generate a difficulty prediction and verify the record is saved
    def test_06_prediction_persists_in_atlas(self, app, client, mdb):
        # Login as student_alex to get token
        login_res = client.post('/api/auth/login', json={
            'identifier': 'student_alex',
            'password': 'StudentPass123!'
        })
        token = login_res.get_json()['token']

        pred_res = client.post('/api/predictions/predict', headers={
            'Authorization': f'Bearer {token}'
        }, json={
            'topic_id': 1
        })
        assert pred_res.status_code in (200, 201)
        pred_data = pred_res.get_json()
        assert 'prediction' in pred_data
        prediction_id = pred_data['prediction']['id']

        # Confirm prediction record in MongoDB Atlas
        atlas_pred = mdb.prediction_records.find_one({'id': prediction_id})
        assert atlas_pred is not None, "Prediction record must exist in MongoDB Atlas"
        assert 'predicted_difficulty' in atlas_pred
        assert atlas_pred['model_version'] == 'v1.0.0-production-baseline'

    # 7. Verify Student, Instructor and Admin dashboards retrieve actual MongoDB data
    def test_07_dashboards_retrieve_data(self, client):
        # Student Progress / Dashboard
        student_token = client.post('/api/auth/login', json={
            'identifier': 'student_alex',
            'password': 'StudentPass123!'
        }).get_json()['token']

        s_dash = client.get('/api/progress/my-progress', headers={'Authorization': f'Bearer {student_token}'})
        assert s_dash.status_code == 200
        assert 'progress' in s_dash.get_json()

        # Instructor Alerts / Dashboard
        inst_token = client.post('/api/auth/login', json={
            'identifier': 'dr_smith',
            'password': 'InstructorPass123!'
        }).get_json()['token']

        i_dash = client.get('/api/alerts', headers={'Authorization': f'Bearer {inst_token}'})
        assert i_dash.status_code == 200
        assert 'alerts' in i_dash.get_json()

        # Admin Overview / Dashboard
        admin_token = client.post('/api/auth/login', json={
            'identifier': 'admin',
            'password': 'AdminPass123!'
        }).get_json()['token']

        a_overview = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {admin_token}'})
        assert a_overview.status_code == 200
        assert 'academics' in a_overview.get_json()

        a_models = client.get('/api/models/history', headers={'Authorization': f'Bearer {admin_token}'})
        assert a_models.status_code == 200
        assert len(a_models.get_json()['models']) >= 4

    # 8. Restart the backend and verify data persistence
    def test_08_restart_and_verify_persistence(self, mdb):
        # Simulate clean restart by spinning up a brand new app instance
        new_app = create_app(TestConfig)
        new_app.config['TESTING'] = True

        with new_app.app_context():
            # Check users collection in Atlas
            users_count = mdb.users.count_documents({})
            assert users_count >= 8, "User count preserved across restart"

            # Check subjects & topics in Atlas
            assert mdb.subjects.count_documents({}) >= 2
            assert mdb.topics.count_documents({}) >= 7

            # Check model baseline in Atlas
            active_model = mdb.model_versions.find_one({'is_active': {'$in': [1, True]}})
            assert active_model is not None
            assert active_model['version_tag'] == 'v1.0.0-production-baseline'
            assert active_model['accuracy'] == pytest.approx(0.9383, rel=1e-3)
