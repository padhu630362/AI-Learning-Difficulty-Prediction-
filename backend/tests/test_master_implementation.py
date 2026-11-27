import io
import json
import pytest
from backend.extensions import db
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, TopicMaterial
from backend.models.chat_notification import Conversation, ConversationParticipant, Notification
from backend.models.user import User


class TestMasterStudentSubjects:
    """Verifies Phase 2: Student Subject Management & Duplicate Prevention."""

    def test_01_student_can_create_subject(self, client, tokens):
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.post('/api/subjects', headers=headers, json={
            'name': 'Cloud Native Systems',
            'code': 'CNS101',
            'academic_term': 'Fall 2026',
            'description': 'Containerization and serverless computing'
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['subject']['name'] == 'Cloud Native Systems'
        assert data['subject']['is_student_created'] is True
        assert data['subject']['student_id'] is not None

    def test_02_duplicate_subject_for_same_student_rejected(self, client, tokens):
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        # Try creating identical subject name with different case & whitespace
        res = client.post('/api/subjects', headers=headers, json={
            'name': '  cloud native systems  ',
            'code': 'CNS102',
            'academic_term': 'Spring 2027'
        })
        assert res.status_code == 409
        data = res.get_json()
        assert 'Duplicate subjects are not permitted' in data['error']

    def test_03_different_student_can_create_same_subject_name(self, client, tokens):
        headers = {'Authorization': f"Bearer {tokens['student2']}"}
        res = client.post('/api/subjects', headers=headers, json={
            'name': 'Cloud Native Systems',
            'code': 'CNS101'
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['subject']['name'] == 'Cloud Native Systems'
        # Code was safely namespaced to prevent global uniqueness conflict
        assert 'CNS101' in data['subject']['code']

    def test_04_student_can_add_manage_own_topics(self, client, tokens, app):
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        with app.app_context():
            u = User.query.filter_by(username='test_student1').first()
            subj = Subject.query.filter_by(student_id=u.id, name='Cloud Native Systems').first()
            subj_id = subj.id

        # 1. Add topic
        res = client.post(f'/api/subjects/{subj_id}/topics', headers=headers, json={
            'name': 'Kubernetes Pod Scheduling',
            'difficulty_level': 'intermediate',
            'order_index': 1,
            'learning_objectives': 'Understand kube-scheduler algorithms'
        })
        assert res.status_code == 201
        topic_id = res.get_json()['topic']['id']

        # 2. Duplicate topic under same subject rejected
        res_dup = client.post(f'/api/subjects/{subj_id}/topics', headers=headers, json={
            'name': 'kubernetes pod scheduling'
        })
        assert res_dup.status_code == 409

        # 3. Update topic
        res_up = client.put(f'/api/subjects/topics/{topic_id}', headers=headers, json={
            'name': 'Advanced Kubernetes Pod Scheduling',
            'difficulty_level': 'advanced'
        })
        assert res_up.status_code == 200
        assert res_up.get_json()['topic']['name'] == 'Advanced Kubernetes Pod Scheduling'

    def test_05_student_forbidden_from_editing_other_student_subject(self, client, tokens, app):
        with app.app_context():
            u1 = User.query.filter_by(username='test_student1').first()
            subj = Subject.query.filter_by(student_id=u1.id).first()
            subj_id = subj.id

        headers = {'Authorization': f"Bearer {tokens['student2']}"}
        res = client.put(f'/api/subjects/{subj_id}', headers=headers, json={
            'name': 'Hacked Subject'
        })
        assert res.status_code == 403


class TestMasterAssessments:
    """Verifies Phase 3: Instructor Guidance, Quizzes, Auto-scoring, and Submissions."""

    def test_01_instructor_creates_objective_quiz(self, client, tokens, app):
        headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        with app.app_context():
            # Create a taught subject if not present
            u_inst = User.query.filter_by(username='test_instructor').first()
            subj = Subject.query.filter_by(instructor_id=u_inst.id).first()
            if not subj:
                subj = Subject(name='Algorithms 101', code='ALG101', instructor_id=u_inst.id)
                db.session.add(subj)
                db.session.commit()
            subj_id = subj.id

            topic = Topic.query.filter_by(subject_id=subj_id).first()
            if not topic:
                topic = Topic(name='Sorting and Searching', subject_id=subj_id)
                db.session.add(topic)
                db.session.commit()
            topic_id = topic.id

        questions = [
            {
                'id': 'q1',
                'question': 'What is the time complexity of binary search?',
                'options': ['O(1)', 'O(log n)', 'O(n)', 'O(n^2)'],
                'correct_option': 'O(log n)'
            },
            {
                'id': 'q2',
                'question': 'Which data structure uses LIFO ordering?',
                'options': ['Queue', 'Stack', 'Tree', 'Graph'],
                'correct_option': 'Stack'
            }
        ]

        res = client.post('/api/assessments', headers=headers, json={
            'subject_id': subj_id,
            'topic_id': topic_id,
            'title': 'Algorithms Diagnostic Quiz',
            'assessment_type': 'quiz',
            'max_marks': 50,
            'passing_marks': 25,
            'weightage': 1.0,
            'assessment_date': '2026-11-01',
            'instructions': 'Answer all objective questions.',
            'questions': questions
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['assessment']['has_questions'] is True
        assert len(data['assessment']['questions']) == 2

    def test_02_student_submits_quiz_auto_grades(self, client, tokens, app):
        with app.app_context():
            quiz = Assessment.query.filter_by(title='Algorithms Diagnostic Quiz').first()
            quiz_id = quiz.id

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        # Student answers Q1 correctly ('O(log n)') and Q2 incorrectly ('Queue')
        res = client.post(f'/api/assessments/{quiz_id}/submit', headers=headers, json={
            'answers': {
                'q1': 'O(log n)',
                'q2': 'Queue'
            },
            'study_time_minutes': 40
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['result']['completion_status'] == 'completed'
        # 1 out of 2 correct = 25 marks out of 50 = 50%
        assert data['result']['marks_obtained'] == 25.0
        assert data['result']['percentage'] == 50.0
        assert data['result']['repeated_errors_count'] == 1

    def test_03_instructor_grades_submission(self, client, tokens, app):
        with app.app_context():
            result = StudentAssessmentResult.query.order_by(StudentAssessmentResult.id.desc()).first()
            result_id = result.id

        headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        res = client.put(f'/api/assessments/results/{result_id}', headers=headers, json={
            'marks_obtained': 30.0,
            'remarks': 'Re-evaluated with partial credit on question 2.'
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data['result']['marks_obtained'] == 30.0
        assert data['result']['remarks'] == 'Re-evaluated with partial credit on question 2.'

    def test_04_student_cannot_grade_submission(self, client, tokens, app):
        with app.app_context():
            result = StudentAssessmentResult.query.order_by(StudentAssessmentResult.id.desc()).first()
            result_id = result.id

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.put(f'/api/assessments/results/{result_id}', headers=headers, json={
            'marks_obtained': 50.0
        })
        assert res.status_code == 403


class TestMasterMaterialUploadAndNLP:
    """Verifies Phase 4: Learning Material Upload & NLP Content Analysis."""

    def test_01_upload_and_analyze_txt(self, client, tokens, app):
        with app.app_context():
            subj = Subject.query.first()
            subj_id = subj.id

        txt_content = (
            "Binary Search Trees and Algorithmic Complexity.\n\n"
            "A binary search tree is a rooted binary tree data structure with the key of each internal node "
            "being greater than all the keys in the respective node's left subtree and less than the keys in a right subtree. "
            "The time complexity of operations depends heavily on the tree balance factor. "
            "In balanced AVL and Red-Black trees, lookup takes logarithmic time O(log n). "
            "Unbalanced trees degrade to linear worst-case performance O(n)."
        )

        data = {
            'subject_id': str(subj_id),
            'file': (io.BytesIO(txt_content.encode('utf-8')), 'binary_trees.txt')
        }

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.post('/api/materials/upload', headers=headers, data=data, content_type='multipart/form-data')
        assert res.status_code == 201
        data = res.get_json()
        assert data['material']['file_type'] == 'txt'
        assert data['material']['readability_score'] is not None
        assert 'key_concepts' in data['material']
        assert len(data['analysis']['challenging_concepts']) > 0
        assert len(data['analysis']['practice_questions']) > 0

    def test_02_upload_and_analyze_csv(self, client, tokens, app):
        with app.app_context():
            subj = Subject.query.first()
            subj_id = subj.id

        csv_content = (
            "algorithm,time_complexity,space_complexity,paradigm\n"
            "MergeSort,O(N log N),O(N),Divide and Conquer\n"
            "QuickSort,O(N log N),O(log N),Divide and Conquer\n"
            "HeapSort,O(N log N),O(1),Comparison Heap\n"
            "Dijkstra,O(E log V),O(V),Greedy Graph\n"
        )

        data = {
            'subject_id': str(subj_id),
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'algorithm_benchmarks.csv')
        }

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.post('/api/materials/upload', headers=headers, data=data, content_type='multipart/form-data')
        assert res.status_code == 201
        data = res.get_json()
        assert data['material']['file_type'] == 'csv'
        assert 'algorithm' in data['material']['summary'].lower() or 'columns' in data['material']['summary'].lower()

    def test_03_reject_unsupported_file_format(self, client, tokens, app):
        with app.app_context():
            subj = Subject.query.first()
            subj_id = subj.id

        data = {
            'subject_id': str(subj_id),
            'file': (io.BytesIO(b'MALICIOUS_EXEC_BYTECODE'), 'malware.exe')
        }

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.post('/api/materials/upload', headers=headers, data=data, content_type='multipart/form-data')
        assert res.status_code == 400
        assert 'Invalid file format' in res.get_json()['error']

    def test_04_material_ai_insight_pipeline(self, client, tokens, app):
        with app.app_context():
            mat = TopicMaterial.query.order_by(TopicMaterial.id.desc()).first()
            mat_id = mat.id

        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.post('/api/predictions/material-insight', headers=headers, json={
            'material_id': mat_id
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data['status'] == 'success'
        assert 'content_analysis' in data
        assert data['content_analysis']['word_count'] > 0
        assert 'provenance' in data
        assert 'v1.0.0-production-baseline' in data['provenance']['ml_model']


class TestMasterDuplicatePrevention:
    """Verifies Phase 5: Removal and Prevention of Duplicate Records, Contacts, and Notifications."""

    def test_01_contacts_list_has_no_duplicates(self, client, tokens):
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.get('/api/chat/contacts', headers=headers)
        assert res.status_code == 200
        contacts = res.get_json()['contacts']
        ids = [c['id'] for c in contacts]
        assert len(ids) == len(set(ids)), "Contact selection list contains duplicate IDs"

    def test_02_conversations_list_deduplicates_by_participant_pair(self, client, tokens):
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        res = client.get('/api/chat/conversations', headers=headers)
        assert res.status_code == 200
        convs = res.get_json()['conversations']
        other_ids = [c['other_participant']['id'] for c in convs if c.get('other_participant')]
        assert len(other_ids) == len(set(other_ids)), "Conversation list contains multiple threads for same contact"

    def test_03_notification_service_idempotency_suppresses_rapid_duplicates(self, app):
        from backend.services.notification_service import create_notification
        with app.app_context():
            u = User.query.filter_by(role='student').first()
            n1 = create_notification(
                user_id=u.id,
                title="Master Test Notification",
                message="Testing deduplication idempotency window.",
                notification_type="academic"
            )
            # Immediate second call with identical message
            n2 = create_notification(
                user_id=u.id,
                title="Master Test Notification",
                message="Testing deduplication idempotency window.",
                notification_type="academic"
            )
            assert n1 is not None
            assert n2 is not None
            # Must return the identical notification record rather than inserting a duplicate
            assert n1.id == n2.id
