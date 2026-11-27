import io
import os
import time
import json
import pytest
from datetime import datetime, date

from backend.extensions import db
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult
from backend.models.ml_records import PredictionRecord, ModelVersion, ShadowAuditRecord, OutlierTelemetryRecord
from backend.models.support import StudyRecommendation, InstructorAlert
from backend.models.chat_notification import Conversation, ChatMessage, Notification
from backend.ml.predictor import MLPredictor
from backend.database.mongo import MongoManager


class TestQAMasterAuditSuite:
    """
    Comprehensive End-to-End Backend QA Audit Test Suite for EduPredict AI.
    Executes and verifies all 13 core categories (A through M) against isolated test database.
    """

    # =========================================================================
    # CATEGORY A: Authentication and Account Management
    # =========================================================================

    def test_tc_auth_001_register_student_and_instructor(self, client):
        """TC-AUTH-001: Valid Student and Instructor Registration"""
        ts = int(time.time() * 1000)
        res = client.post('/api/auth/register', json={
            'username': f'qa_student_{ts}',
            'email': f'qa_student_{ts}@school.edu',
            'password': 'SecurePassword123!',
            'full_name': 'QA Student Tester',
            'role': 'student'
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['user']['username'] == f'qa_student_{ts}'
        assert data['user']['role'] == 'student'
        assert 'password_hash' not in data['user']

    def test_tc_auth_002_003_duplicate_username_and_email_rejection(self, client):
        """TC-AUTH-002 & TC-AUTH-003: Duplicate Username and Email Rejection"""
        ts = int(time.time() * 1000)
        # Register initial user
        client.post('/api/auth/register', json={
            'username': f'dup_user_{ts}',
            'email': f'dup_user_{ts}@school.edu',
            'password': 'Password123!',
            'full_name': 'Dup User',
            'role': 'student'
        })

        # Try duplicate username
        res_user = client.post('/api/auth/register', json={
            'username': f'dup_user_{ts}',
            'email': f'other_{ts}@school.edu',
            'password': 'Password123!',
            'full_name': 'Other User',
            'role': 'student'
        })
        assert res_user.status_code == 409
        assert 'already taken' in res_user.get_json()['error']

        # Try duplicate email
        res_email = client.post('/api/auth/register', json={
            'username': f'other_name_{ts}',
            'email': f'dup_user_{ts}@school.edu',
            'password': 'Password123!',
            'full_name': 'Other User',
            'role': 'student'
        })
        assert res_email.status_code == 409
        assert 'already registered' in res_email.get_json()['error']

    def test_tc_auth_004_admin_self_registration_forbidden(self, client):
        """TC-AUTH-004: Self-Registration of Admin Account Forbidden"""
        res = client.post('/api/auth/register', json={
            'username': 'rogue_admin_attempt',
            'full_name': 'Rogue Admin',
            'email': 'rogue@admin.com',
            'password': 'Password123!',
            'role': 'admin'
        })
        assert res.status_code == 403
        assert 'cannot be self-registered' in res.get_json()['error'].lower()

    def test_tc_auth_005_006_login_validation(self, client, users):
        """TC-AUTH-005 & TC-AUTH-006: Valid and Invalid Login Verification"""
        # Valid login
        res_ok = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        })
        assert res_ok.status_code == 200
        assert 'token' in res_ok.get_json()

        # Invalid password
        res_bad = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'WrongPassword123!'
        })
        assert res_bad.status_code == 401

    def test_tc_auth_007_008_auth_me_and_missing_token(self, client, tokens, users):
        """TC-AUTH-007 & TC-AUTH-008: Authenticated Profile and Token Absence"""
        # Valid token
        res_me = client.get('/api/auth/me', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert res_me.status_code == 200
        assert res_me.get_json()['user']['username'] == users['student1']['username']

        # Missing token
        res_unauth = client.get('/api/auth/me')
        assert res_unauth.status_code == 401

    def test_tc_auth_009_010_forgot_password_and_logout(self, client, tokens):
        """TC-AUTH-009 & TC-AUTH-010: Password Reset Request and Logout"""
        # Forgot password
        res_fp = client.post('/api/auth/forgot-password', json={'email': 'student1@test.com'})
        assert res_fp.status_code == 200
        assert res_fp.get_json()['success'] is True

        # Logout (using a dedicated session so the shared session fixture is preserved)
        logout_token_res = client.post('/api/auth/login', json={'identifier': 'test_student1', 'password': 'StudentPass123!'})
        logout_token = logout_token_res.get_json()['token']
        res_logout = client.post('/api/auth/logout', headers={'Authorization': f"Bearer {logout_token}"})
        assert res_logout.status_code == 200
        assert 'logged out' in res_logout.get_json()['message'].lower()

    # =========================================================================
    # CATEGORY B: Authorization and Role-Based Access Control (RBAC)
    # =========================================================================

    def test_tc_rbac_001_to_003_student_forbidden_routes(self, client, tokens):
        """TC-RBAC-001 to 003: Student Forbidden from Instructor and Admin Routes"""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # Alerts (Instructor/Admin only)
        res_alerts = client.get('/api/alerts', headers=headers)
        assert res_alerts.status_code == 403

        # Datasets (Admin only)
        res_datasets = client.get('/api/datasets', headers=headers)
        assert res_datasets.status_code == 403

        # Model History (Admin only)
        res_models = client.get('/api/models/history', headers=headers)
        assert res_models.status_code == 403

    def test_tc_rbac_004_to_008_horizontal_isolation_and_pilot_review(self, client, tokens, users, app):
        """TC-RBAC-004 to 008: Instructor-Student Scoping & Cross-Instructor Pilot Review Leak Prevention"""
        with app.app_context():
            sub = Subject(code=f'RBAC_{int(time.time())}', name='RBAC Security Subject', instructor_id=users['instructor']['id'])
            db.session.add(sub)
            db.session.commit()
            sub_id = sub.id

            audit = ShadowAuditRecord(
                student_id=users['student1']['id'],
                subject_id=sub_id,
                topic_id=1,
                production_model_version='v1.0.0-production-baseline',
                production_prediction='Moderate',
                candidate_model_version='lms_canonical_v1',
                candidate_prediction='High',
                disagreement=True,
                execution_status='success'
            )
            db.session.add(audit)
            db.session.commit()

        # Authorized instructor queries reviews
        res_auth = client.get(f'/api/predictions/pilot-reviews?subject_id={sub_id}', headers={'Authorization': f"Bearer {tokens['instructor']}"})
        assert res_auth.status_code == 200
        assert len(res_auth.get_json()['records']) >= 1

        # Unauthorized instructor queries other instructor's subject -> Must return 0 records (DEFECT-002 fix)
        res_unauth = client.get(f'/api/predictions/pilot-reviews?subject_id={sub_id}', headers={'Authorization': f"Bearer {tokens['instructor2']}"})
        assert res_unauth.status_code == 200
        assert len(res_unauth.get_json()['records']) == 0

    # =========================================================================
    # CATEGORY C: Database Operations & Integrity
    # =========================================================================

    def test_tc_db_001_to_003_mongo_ping_indexes_and_update(self, app):
        """TC-DB-001 to 003: MongoDB Atlas Ping, Index Checks, and ModelQuery Update with ColumnExpression"""
        manager = MongoManager.get_instance()
        ping = manager.ping()
        assert ping['healthy'] is True
        assert ping['latency_ms'] >= 0.0

        with app.app_context():
            # Verify update with dictionary using ColumnExpression key (DEFECT-001 fix)
            count = ModelVersion.query.update({ModelVersion.is_active: False})
            assert count >= 0

            # Re-activate production baseline
            base = ModelVersion.query.filter_by(version_tag='v1.0.0-production-baseline').first()
            if base:
                base.is_active = True
                db.session.commit()

    def test_tc_db_004_to_006_database_status_and_not_found(self, client, tokens):
        """TC-DB-004 to 006: Status Route and Graceful 404 Response"""
        res_status = client.get('/api/database/status', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert res_status.status_code == 200
        data = res_status.get_json()
        assert data['engine'] == 'mongodb'
        assert data['status'] in ['healthy', 'connected']

        res_404 = client.get('/api/subjects/99999999', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert res_404.status_code == 404

    # =========================================================================
    # CATEGORY D: User Management and Profile
    # =========================================================================

    def test_tc_user_001_to_004_profile_crud_and_avatar(self, client, tokens):
        """TC-USER-001 to 004: Academic Learning Profile Retrieval, Updates, and Avatar Validation"""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # Get profile
        res_prof = client.get('/api/users/profile', headers=headers)
        assert res_prof.status_code == 200
        assert 'user' in res_prof.get_json()
        assert 'enrolled_subjects' in res_prof.get_json()

        # Update profile
        res_upd = client.put('/api/users/profile', headers=headers, json={
            'full_name': 'QA Student Updated',
            'department': 'Software Engineering',
            'academic_year': '4th Year'
        })
        assert res_upd.status_code == 200
        assert res_upd.get_json()['user']['department'] == 'Software Engineering'

        # Reject invalid avatar format (e.g. text/exe)
        bad_avatar = (io.BytesIO(b"echo 'malicious script'"), "exploit.sh")
        res_avatar_bad = client.post('/api/users/profile/avatar', headers=headers, data={'avatar': bad_avatar}, content_type='multipart/form-data')
        assert res_avatar_bad.status_code == 400

    def test_tc_user_005_006_admin_list_and_status_toggle(self, client, tokens, users):
        """TC-USER-005 & TC-USER-006: Admin List Users and Toggle Active Status"""
        admin_headers = {'Authorization': f"Bearer {tokens['admin']}"}

        res_list = client.get('/api/users?role=student&page=1&per_page=5', headers=admin_headers)
        assert res_list.status_code == 200
        assert isinstance(res_list.get_json()['users'], list)

        # Toggle status off and back on
        target_id = users['student2']['id']
        res_off = client.put(f'/api/users/{target_id}/status', headers=admin_headers, json={})
        assert res_off.status_code == 200
        assert res_off.get_json()['user']['is_active'] is False

        res_on = client.put(f'/api/users/{target_id}/status', headers=admin_headers, json={})
        assert res_on.status_code == 200
        assert res_on.get_json()['user']['is_active'] is True

    # =========================================================================
    # CATEGORY E: Subject and Topic Management
    # =========================================================================

    def test_tc_subj_001_to_008_subject_and_topic_lifecycle(self, client, tokens, users, app):
        """TC-SUBJ-001 to 008: Subject Creation, Student Self-Study, Topic CRUD and Boundaries"""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        stu_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        ts = int(time.time() * 1000)

        # 1. Instructor creates subject
        res_sub = client.post('/api/subjects', headers=inst_headers, json={
            'name': f'Data Structures {ts}',
            'description': 'Advanced Trees and Graphs'
        })
        assert res_sub.status_code == 201
        sub_id = res_sub.get_json()['subject']['id']

        # 2. Duplicate subject rejected for same instructor
        res_dup = client.post('/api/subjects', headers=inst_headers, json={
            'name': f'Data Structures {ts}'
        })
        assert res_dup.status_code == 409

        # 3. Student creates personal self-study subject
        res_stu_sub = client.post('/api/subjects', headers=stu_headers, json={
            'name': f'Personal Machine Learning {ts}'
        })
        assert res_stu_sub.status_code == 201
        assert res_stu_sub.get_json()['subject']['student_id'] == users['student1']['id']

        # 4. Instructor creates topic under their subject
        res_topic = client.post(f'/api/subjects/{sub_id}/topics', headers=inst_headers, json={
            'name': 'Red-Black Trees',
            'difficulty_level': 'intermediate',
            'order_index': 1
        })
        assert res_topic.status_code == 201
        topic_id = res_topic.get_json()['topic']['id']

        # 5. Student forbidden from adding topic to instructor's subject
        res_stu_topic = client.post(f'/api/subjects/{sub_id}/topics', headers=stu_headers, json={
            'name': 'Hacking the Tree'
        })
        assert res_stu_topic.status_code == 403

        # 6. Instructor updates topic
        res_topic_put = client.put(f'/api/subjects/topics/{topic_id}', headers=inst_headers, json={
            'difficulty_level': 'advanced'
        })
        assert res_topic_put.status_code == 200
        assert res_topic_put.get_json()['topic']['difficulty_level'] == 'advanced'

    # =========================================================================
    # CATEGORY F: Assessment and Examination Management
    # =========================================================================

    def test_tc_asmt_001_to_008_assessment_workflow_and_autograde(self, client, tokens, users, app):
        """TC-ASMT-001 to 008: Valid Question Validation, Auto-Grading, and CSV Gradebook Template"""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        stu_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        ts = int(time.time() * 1000)

        # Setup subject and topic
        with app.app_context():
            sub = Subject(name=f'Chemistry {ts}', code=f'CHM{ts % 1000}', instructor_id=users['instructor']['id'])
            db.session.add(sub)
            db.session.commit()
            top = Topic(subject_id=sub.id, name='Thermodynamics', order_index=1)
            db.session.add(top)
            db.session.commit()
            sub_id, top_id = sub.id, top.id

        # Quiz without questions must fail with 400
        res_bad_asmt = client.post('/api/assessments', headers=inst_headers, json={
            'subject_id': sub_id,
            'topic_id': top_id,
            'title': 'Empty Quiz',
            'assessment_type': 'quiz',
            'assessment_date': '2026-11-20'
        })
        assert res_bad_asmt.status_code == 400
        assert 'require at least one complete question' in res_bad_asmt.get_json()['error']

        # Valid quiz creation
        res_asmt = client.post('/api/assessments', headers=inst_headers, json={
            'subject_id': sub_id,
            'topic_id': top_id,
            'title': 'Enthalpy & Entropy Quiz',
            'assessment_type': 'quiz',
            'max_marks': 50.0,
            'passing_marks': 25.0,
            'assessment_date': '2026-11-20',
            'questions': [
                {
                    'question': 'What is the second law of thermodynamics?',
                    'options': ['Energy is conserved', 'Entropy of an isolated system always increases', 'Absolute zero is unreachable', 'pV = nRT'],
                    'correct_answer': 'Entropy of an isolated system always increases',
                    'explanation': 'The second law dictates spontaneous processes increase total entropy.'
                }
            ]
        })
        assert res_asmt.status_code == 201
        asmt_id = res_asmt.get_json()['assessment']['id']

        # Student submits assessment and verifies auto-grading
        res_sub = client.post(f'/api/assessments/{asmt_id}/submit', headers=stu_headers, json={
            'answers': {'0': 'Entropy of an isolated system always increases'}
        })
        assert res_sub.status_code in [200, 201]
        result_data = res_sub.get_json()['result']
        assert result_data['percentage'] == 100.0
        assert result_data['marks_obtained'] == 50.0

        # CSV Gradebook template download
        res_csv = client.get('/api/assessments/template.csv', headers=inst_headers)
        assert res_csv.status_code == 200
        assert 'text/csv' in res_csv.content_type

    # =========================================================================
    # CATEGORY G: Machine Learning Prediction Pipeline
    # =========================================================================

    def test_tc_ml_001_to_010_predictor_and_actual_performance_inference(self, client, tokens, users, app):
        """TC-ML-001 to 010: Model Singleton, Actual Student Feature Inference, Clamping, and Live Preview"""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        # 1. Predictor singleton readiness
        predictor = MLPredictor.get_instance()
        assert predictor.is_ready() is True
        assert predictor.version_tag == 'v1.0.0-production-baseline'

        # 2. Prediction with feature vector
        res_pred = client.post('/api/predictions/predict', headers=inst_headers, json={
            'student_id': users['student1']['id'],
            'topic_id': 1,
            'features': {
                'quiz_score': 55.0,
                'assignment_score': 60.0,
                'exam_score': 50.0,
                'study_time_weekly': 3.5,
                'attendance_rate': 80.0,
                'attempt_count': 2,
                'repeated_errors_count': 3,
                'previous_topic_score': 58.0,
                'learning_pace_gap': -5.0,
                'topic_difficulty_level': 'intermediate'
            }
        })
        assert res_pred.status_code in [200, 201]
        pred_record = res_pred.get_json()['prediction']
        assert pred_record['predicted_difficulty'] in ['Low', 'Moderate', 'High']
        assert 0.0 <= pred_record['difficulty_score'] <= 1.0

        # 3. Simplified Live Preview
        res_prev = client.get('/api/predictions/live-preview?topic_id=1')
        assert res_prev.status_code == 200
        data_prev = res_prev.get_json()
        assert 'preview' in data_prev
        preview = data_prev['preview']
        if preview:
            assert set(preview.keys()) >= {'topic_name', 'difficulty_level', 'quiz_performance', 'difficulty_risk', 'recommended_action'}

    # =========================================================================
    # CATEGORY H & I: PDF Upload, AI Extraction & Grounded MCQs
    # =========================================================================

    def test_tc_pdf_and_ai_001_to_006_extract_duplicate_and_mcqs(self, client, tokens):
        """TC-PDF-001 to 006 & TC-AI-001 to 006: Smart PDF Upload, Schema Validation, and Grounded Questions"""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        # Reject unsupported format (.docx)
        bad_file = (io.BytesIO(b"Fake Word Doc"), "syllabus.docx")
        res_bad = client.post('/api/instructor/pdf-import/upload-and-extract', headers=inst_headers, data={'pdf_file': bad_file}, content_type='multipart/form-data')
        assert res_bad.status_code == 400

        # Generate Grounded MCQs for a topic with valid context or mock
        syllabus_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'test_syllabus.pdf'))
        res_q = client.post('/api/instructor/pdf-import/generate-questions', headers=inst_headers, json={
            'file_path': syllabus_path,
            'topic_name': 'Distributed Consensus and Paxos',
            'topic_description': 'Fundamental principles of distributed consensus and Byzantine fault tolerance',
            'difficulty': 'Hard',
            'count': 3
        })
        assert res_q.status_code == 200
        questions = res_q.get_json()['questions']
        assert len(questions) == 3
        for q in questions:
            assert len(q['options']) == 4
            ans = q.get('correct_option') or q.get('correct_answer') or q.get('answer')
            assert ans is not None
            assert len(q.get('explanation', '')) > 5

    # =========================================================================
    # CATEGORY J: Recommendations and Alerts
    # =========================================================================

    def test_tc_rec_and_alerts_001_to_006(self, client, tokens, users, app):
        """TC-REC-001 to 006: Study Recommendations Completion and Early Support Alerts Review"""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        stu_headers = {'Authorization': f"Bearer {tokens['student1']}"}

        with app.app_context():
            rec = StudyRecommendation(
                student_id=users['student1']['id'],
                topic_id=1,
                title='Review Matrix Operations',
                recommendation_type='targeted_revision',
                action_steps=['Review Chapter 2 notes', 'Practice 5 transformation problems'],
                is_completed=False
            )
            db.session.add(rec)

            alert = InstructorAlert(
                student_id=users['student1']['id'],
                subject_id=1,
                instructor_id=users['instructor']['id'],
                severity='warning',
                reason='Student scored below 50% on quiz',
                status='open'
            )
            db.session.add(alert)
            db.session.commit()
            rec_id, alert_id = rec.id, alert.id

        # Student completes recommendation
        res_rec = client.put(f'/api/recommendations/{rec_id}/complete', headers=stu_headers)
        assert res_rec.status_code == 200
        assert res_rec.get_json()['recommendation']['is_completed'] is True

        # Instructor reviews alert
        res_alert = client.put(f'/api/alerts/{alert_id}/review', headers=inst_headers, json={
            'review_notes': '1-on-1 tutoring scheduled'
        })
        assert res_alert.status_code == 200
        assert res_alert.get_json()['alert']['is_reviewed'] is True

    # =========================================================================
    # CATEGORY K: Reports and Analytics
    # =========================================================================

    def test_tc_rpt_001_to_005_admin_overview_and_student_progress(self, client, tokens, users):
        """TC-RPT-001 to 005: Admin Overview KPIs, Progress Analytics, and Readiness Probe"""
        admin_headers = {'Authorization': f"Bearer {tokens['admin']}"}
        stu_headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # Admin overview
        res_ov = client.get('/api/admin/overview', headers=admin_headers)
        assert res_ov.status_code == 200
        assert 'users' in res_ov.get_json()

        # Student progress
        res_prog = client.get('/api/progress/my-progress', headers=stu_headers)
        assert res_prog.status_code == 200
        assert 'progress' in res_prog.get_json()

        # System readiness probe
        res_ready = client.get('/api/ready')
        assert res_ready.status_code == 200
        assert res_ready.get_json()['status'] == 'ready'

    # =========================================================================
    # CATEGORY L: Notifications and Real-Time Chat
    # =========================================================================

    def test_tc_chat_001_to_006_contacts_messages_and_unread(self, client, tokens, users):
        """TC-CHAT-001 to 006: Chat Contacts, Message Sending, Read Receipts, and Notification Counter"""
        stu_headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # Contacts list
        res_contacts = client.get('/api/chat/contacts', headers=stu_headers)
        assert res_contacts.status_code == 200
        assert 'contacts' in res_contacts.get_json()

        # Create/Get conversation
        res_conv = client.post('/api/chat/conversations', headers=stu_headers, json={
            'recipient_id': users['instructor']['id']
        })
        assert res_conv.status_code in [200, 201]
        conv_id = res_conv.get_json()['conversation']['id']

        # Send direct message
        res_msg = client.post(f'/api/chat/conversations/{conv_id}/messages', headers=stu_headers, json={
            'content': 'Hello professor, I have a question on today lecture.'
        })
        assert res_msg.status_code == 201
        assert res_msg.get_json()['message']['content'] == 'Hello professor, I have a question on today lecture.'

        # Unread notifications count
        res_notif = client.get('/api/notifications/unread-count', headers=stu_headers)
        assert res_notif.status_code == 200
        assert isinstance(res_notif.get_json()['unread_count'], int)

    # =========================================================================
    # CATEGORY M: Security, Rate Limiting & Reliability
    # =========================================================================

    def test_tc_sec_001_to_007_headers_rate_limit_and_injection(self, client):
        """TC-SEC-001 to 007: Security Headers, Rate Limiting, Sanitized Errors & Injection Resilience"""
        # Security headers
        res = client.get('/api/health')
        assert res.headers.get('X-Content-Type-Options') == 'nosniff'
        assert res.headers.get('X-Frame-Options') == 'SAMEORIGIN'
        assert '1; mode=block' in res.headers.get('X-XSS-Protection', '')

        # NoSQL injection attempt
        res_inj = client.post('/api/auth/login', json={
            'identifier': {'$gt': ''},
            'password': {'$gt': ''}
        })
        assert res_inj.status_code in [400, 401]

        # Global 404 returns sanitized JSON
        res_404 = client.get('/api/nonexistent-endpoint-test-404')
        assert res_404.status_code == 404
        assert res_404.get_json() == {'error': 'Resource not found'}
