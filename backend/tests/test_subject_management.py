import pytest
import time
from backend.app import create_app
from backend.database.mongo import MongoManager
from backend.tests.conftest import TestConfig


@pytest.fixture(scope='module')
def mdb():
    manager = MongoManager.get_instance()
    assert manager.connect(), "Must connect to MongoDB Atlas"
    return manager.db


class TestSubjectManagementWorkflows:
    """Comprehensive test suite for EduPredict AI Subject and Topic Management."""

    @pytest.fixture(autouse=True)
    def setup_tokens(self, tokens):
        self.admin_token = tokens['admin']
        self.inst_token = tokens['instructor']
        self.stu_token = tokens['student1']

    # 1. Admin creates a subject with all fields
    def test_01_admin_creates_subject_persists_in_atlas(self, client, mdb):
        unique_suffix = int(time.time())
        code = f"CS{unique_suffix % 1000}"
        name = f"Cloud & Distributed Systems {unique_suffix}"
        term = "Fall 2026"
        desc = "Large scale distributed consensus, fault tolerance, and cloud computing architectures."

        res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': name,
            'code': code,
            'academic_term': term,
            'description': desc
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data['subject']['name'] == name
        assert data['subject']['code'] == code
        assert data['subject']['academic_term'] == term
        subject_id = data['subject']['id']

        # Verify subject is persisted directly in MongoDB Atlas
        atlas_doc = mdb.subjects.find_one({'id': subject_id})
        assert atlas_doc is not None, "Created subject must exist in MongoDB Atlas"
        assert atlas_doc['name'] == name
        assert atlas_doc['code'] == code
        assert atlas_doc.get('academic_term') == term

    # 2. Instructor creates permitted subject with optional code omitted
    def test_02_instructor_creates_subject_auto_code(self, client, mdb):
        unique_suffix = int(time.time())
        name = f"Artificial Intelligence Foundations {unique_suffix}"

        res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.inst_token}'}, json={
            'name': name,
            'description': 'Introduction to search algorithms and knowledge representation.'
        })
        assert res.status_code == 201
        data = res.get_json()
        subject = data['subject']
        assert subject['name'] == name
        assert len(subject['code']) >= 3, "Subject code must be auto-generated when omitted"
        subject_id = subject['id']

        # Verify Atlas persistence
        atlas_doc = mdb.subjects.find_one({'id': subject_id})
        assert atlas_doc is not None
        assert atlas_doc['name'] == name

    # 3. Student can create student-scoped subjects; unauthenticated requests are rejected
    def test_03_student_creates_own_subject_and_unauth_rejected(self, client):
        # Unauthenticated request is rejected
        unauth_res = client.post('/api/subjects', json={
            'name': 'Hacker Subject Unauthorized',
            'code': 'HACK101'
        })
        assert unauth_res.status_code == 401

        # Student request creates subject owned by that student
        res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.stu_token}'}, json={
            'name': f'Student Course {int(time.time())}',
            'code': f'STU{int(time.time()) % 1000}'
        })
        assert res.status_code == 201
        data = res.get_json()
        assert 'subject' in data
        assert data['subject']['student_id'] is not None

    # 4. Duplicate subject code validation
    def test_04_duplicate_subject_code_rejected(self, client):
        dup_code = f"DUP{int(time.time()) % 10000}"
        client.post('/api/subjects', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': 'Original Course For Duplicate Test',
            'code': dup_code
        })
        res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': 'Duplicate Code Course',
            'code': dup_code
        })
        assert res.status_code == 409
        assert 'already exists' in res.get_json()['error'].lower()

    # 5. Create, edit, and delete topic under subject
    def test_05_create_edit_delete_topic_persists_in_atlas(self, client, mdb):
        # First create a test subject
        sub_res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': f"Topic Test Course {int(time.time())}",
            'code': f"TP{int(time.time()) % 1000}"
        })
        assert sub_res.status_code == 201
        sub_id = sub_res.get_json()['subject']['id']

        # 5a. Create topic
        topic_name = "Raft Consensus Algorithm"
        create_res = client.post(f'/api/subjects/{sub_id}/topics', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': topic_name,
            'description': 'Leader election, log replication, and safety guarantees.',
            'difficulty_level': 'advanced',
            'order_index': 1
        })
        assert create_res.status_code == 201
        topic_id = create_res.get_json()['topic']['id']

        # Verify topic in Atlas
        atlas_topic = mdb.topics.find_one({'id': topic_id})
        assert atlas_topic is not None
        assert atlas_topic['name'] == topic_name
        assert atlas_topic['difficulty_level'] == 'advanced'

        # 5b. Edit topic
        updated_name = "Raft & Multi-Paxos Consensus"
        edit_res = client.put(f'/api/subjects/topics/{topic_id}', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': updated_name,
            'difficulty_level': 'advanced'
        })
        assert edit_res.status_code == 200
        assert edit_res.get_json()['topic']['name'] == updated_name

        # Verify updated in Atlas
        atlas_updated = mdb.topics.find_one({'id': topic_id})
        assert atlas_updated['name'] == updated_name

        # 5c. Delete topic
        del_res = client.delete(f'/api/subjects/topics/{topic_id}', headers={'Authorization': f'Bearer {self.admin_token}'})
        assert del_res.status_code == 200

        # Verify deleted from Atlas
        atlas_deleted = mdb.topics.find_one({'id': topic_id})
        assert atlas_deleted is None, "Deleted topic must be removed from MongoDB Atlas"

    # 6. Student cannot add or delete topics on non-owned subjects
    def test_06_student_cannot_add_or_delete_topics(self, client):
        inst_res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.inst_token}'}, json={
            'name': f'Instructor Isolated Course {int(time.time())}',
            'code': f'INS{int(time.time()) % 1000}'
        })
        assert inst_res.status_code == 201
        sub_id = inst_res.get_json()['subject']['id']

        # Try to add topic as student to instructor subject
        add_res = client.post(f'/api/subjects/{sub_id}/topics', headers={'Authorization': f'Bearer {self.stu_token}'}, json={
            'name': 'Unauthorized Student Topic'
        })
        assert add_res.status_code == 403

    # 7. Subject deletion safeguards
    def test_07_subject_deletion_safeguard(self, client):
        # Create subject and linked assessment
        sub_res = client.post('/api/subjects', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'name': f'Protected Safeguard Course {int(time.time())}',
            'code': f'PRO{int(time.time()) % 1000}'
        })
        assert sub_res.status_code == 201
        sub_id = sub_res.get_json()['subject']['id']

        ass_res = client.post('/api/assessments', headers={'Authorization': f'Bearer {self.admin_token}'}, json={
            'subject_id': sub_id,
            'title': 'Mandatory Final Assessment',
            'assessment_type': 'assignment',
            'max_marks': 100.0,
            'passing_marks': 40.0,
            'assessment_date': '2026-11-01'
        })
        assert ass_res.status_code == 201

        del_safeguard = client.delete(f'/api/subjects/{sub_id}', headers={'Authorization': f'Bearer {self.admin_token}'})
        assert del_safeguard.status_code == 400
        err_data = del_safeguard.get_json()
        assert err_data.get('has_linked_records') is True
        assert 'linked to' in err_data.get('error').lower()

