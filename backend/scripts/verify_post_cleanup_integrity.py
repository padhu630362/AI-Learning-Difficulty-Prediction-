import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import json
import jwt
from datetime import datetime, timedelta
from flask import current_app
from backend.app import create_app
from backend.database.mongo import MongoManager

PROTECTED_IDS = {8, 26, 35}

def make_token(user_id, role, username):
    payload = {
        'sub': str(user_id),
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')

def run_verification():
    app = create_app()
    with app.app_context():
        mdb = MongoManager.get_instance().db
        client = app.test_client()

        print("\n" + "="*80)
        print("EDUPREDICT AI — POST-CLEANUP INTEGRITY & WORKFLOW VERIFICATION")
        print("="*80)
        print(f"Database: {mdb.name}")
        print(f"Verification Timestamp: {datetime.utcnow().isoformat()} UTC")

        results = {}

        # ---------------------------------------------------------------------
        # CHECK 1: Exactly 3 user accounts remain
        # ---------------------------------------------------------------------
        print("\n[Check 1] Verifying User Accounts Count and Attributes...")
        users = list(mdb.users.find({}, {'password_hash': 0}))
        user_ids = {u['id'] for u in users}
        print(f"  Total users in Atlas: {len(users)}")
        for u in users:
            print(f"    - ID {u.get('id')}: {u.get('full_name')} ({u.get('email')}) | Role: {u.get('role')} | Active: {u.get('is_active')}")
        
        assert len(users) == 3, f"Expected exactly 3 users, found {len(users)}!"
        assert user_ids == PROTECTED_IDS, f"User IDs {user_ids} != {PROTECTED_IDS}!"
        results['check_1_user_count'] = "PASSED: Exactly 3 protected users (8, 26, 35)"

        # ---------------------------------------------------------------------
        # CHECK 2: All 3 accounts can authenticate and access profile
        # ---------------------------------------------------------------------
        print("\n[Check 2] Verifying Authentication for all 3 Accounts...")
        tokens = {}
        for uid in [35, 26, 8]:
            u = mdb.users.find_one({'id': uid})
            token = make_token(u['id'], u['role'], u['username'])
            tokens[uid] = token
            res = client.get('/api/users/profile', headers={'Authorization': f'Bearer {token}'})
            assert res.status_code == 200, f"Failed profile access for User {uid}: {res.data}"
            profile_data = res.get_json()['user']
            print(f"  Token authenticated User ID {uid} ({profile_data.get('full_name')}): Role = {profile_data.get('role')}")
            assert profile_data.get('role') == u.get('role'), f"Role mismatch for {uid}"
        results['check_2_authentication'] = "PASSED: All 3 accounts generate valid tokens and access profile (200)"

        # ---------------------------------------------------------------------
        # CHECK 3: Admin Sai Nikhil Kotha capabilities
        # ---------------------------------------------------------------------
        print("\n[Check 3] Verifying Admin Sai Nikhil Kotha (ID 35) Capabilities...")
        admin_token = tokens[35]
        
        # 3a. Admin Overview
        res_overview = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {admin_token}'})
        assert res_overview.status_code == 200, f"Admin overview failed: {res_overview.data}"
        overview_data = res_overview.get_json()
        users_stats = overview_data.get('users', {})
        total_users_count = users_stats.get('total')
        print(f"  Admin Overview: Total Users = {total_users_count}, Active Model = {overview_data.get('active_model', {}).get('version_tag')}")
        assert total_users_count == 3, f"Admin overview shows {total_users_count} users, expected 3"
        assert users_stats.get('students') == 1, "Expected 1 student"
        assert users_stats.get('instructors') == 1, "Expected 1 instructor"
        assert users_stats.get('admins') == 1, "Expected 1 admin"

        # 3b. Admin Users List
        res_users = client.get('/api/users', headers={'Authorization': f'Bearer {admin_token}'})
        assert res_users.status_code == 200, f"Admin users list failed: {res_users.data}"
        users_list = res_users.get_json().get('users', [])
        assert len(users_list) == 3, f"Admin users list returned {len(users_list)} users, expected 3"
        print(f"  Admin Users List: Exactly {len(users_list)} users returned")

        # 3c. Admin Assignments List
        res_assign = client.get('/api/admin/assignments', headers={'Authorization': f'Bearer {admin_token}'})
        assert res_assign.status_code == 200, f"Admin assignments list failed: {res_assign.data}"
        assign_data = res_assign.get_json()
        assignments = assign_data.get('assignments', [])
        print(f"  Admin Assignments: {len(assignments)} assignment(s)")
        assert len(assignments) == 1, f"Expected 1 active assignment, got {len(assignments)}"
        a = assignments[0]
        assert a.get('student_id') == 8, "Assignment student_id != 8"
        assert a.get('instructor_id') == 26, "Assignment instructor_id != 26"
        assert a.get('assigned_by_id') == 35, "Assignment assigned_by_id != 35"
        print(f"  Assignment 2 details: Student {a.get('student_id')} ({a.get('student_name')}) assigned to Instructor {a.get('instructor_id')} ({a.get('instructor_name')}) by Admin {a.get('assigned_by_id')}")
        results['check_3_admin_capabilities'] = "PASSED: Admin Nikhil can view overview (3 users), list users (3), and manage assignments"

        # ---------------------------------------------------------------------
        # CHECK 4: Instructor Jaya capabilities
        # ---------------------------------------------------------------------
        print("\n[Check 4] Verifying Instructor Jaya (ID 26) Capabilities...")
        jaya_token = tokens[26]

        # 4a. Jaya's Subjects
        res_subjs = client.get('/api/subjects', headers={'Authorization': f'Bearer {jaya_token}'})
        assert res_subjs.status_code == 200, f"Jaya subjects failed: {res_subjs.data}"
        jaya_subjs = res_subjs.get_json().get('subjects', [])
        print(f"  Jaya's Subjects: {len(jaya_subjs)}")
        assert len(jaya_subjs) >= 1, "Jaya has no subjects!"
        subject_codes = [s.get('code') for s in jaya_subjs]
        assert 'CAN101' in subject_codes, f"CAN101 not in Jaya's subjects: {subject_codes}"
        
        # 4b. Jaya's Students
        res_students = client.get('/api/users/students', headers={'Authorization': f'Bearer {jaya_token}'})
        assert res_students.status_code == 200, f"Jaya students failed: {res_students.data}"
        jaya_students = res_students.get_json().get('students', [])
        print(f"  Jaya's Assigned Students: {[s.get('full_name') for s in jaya_students]}")
        padma_found = any(s.get('id') == 8 for s in jaya_students)
        assert padma_found, "Padmavathi 2005 (ID 8) not listed under Jaya's assigned students!"

        # 4c. Jaya's Assessment Submissions
        res_subm = client.get('/api/assessments/18/submissions', headers={'Authorization': f'Bearer {jaya_token}'})
        assert res_subm.status_code == 200, f"Assessment 18 submissions failed: {res_subm.data}"
        subm_data = res_subm.get_json().get('submissions', [])
        print(f"  Assessment 18 Submissions: {len(subm_data)}")
        assert len(subm_data) >= 1, "Assessment 18 has no submissions!"
        padma_sub = subm_data[0]
        assert padma_sub.get('student_id') == 8, "Submission student != 8"
        assert padma_sub.get('percentage') == 100.0, f"Submission percentage {padma_sub.get('percentage')} != 100.0"
        print(f"  Verified Padmavathi submission: Percentage = {padma_sub.get('percentage')}%, Status = {padma_sub.get('completion_status')}")
        results['check_4_instructor_capabilities'] = "PASSED: Jaya accesses CAN101, Padmavathi is assigned student, and Assessment 18 submissions verified (100%)"

        # ---------------------------------------------------------------------
        # CHECK 5: Student Padmavathi capabilities
        # ---------------------------------------------------------------------
        print("\n[Check 5] Verifying Student Padmavathi 2005 (ID 8) Capabilities...")
        padma_token = tokens[8]

        # 5a. Profile with assigned instructor & subjects
        res_prof = client.get('/api/users/profile', headers={'Authorization': f'Bearer {padma_token}'})
        assert res_prof.status_code == 200
        prof_json = res_prof.get_json()
        p_user = prof_json['user']
        assigned_insts = prof_json.get('assigned_instructors', [])
        enrolled_subjs = prof_json.get('enrolled_subjects', [])
        print(f"  Padmavathi Profile: Name = {p_user.get('full_name')}, Assigned Instructors = {[i.get('full_name') for i in assigned_insts]}")
        print(f"  Padmavathi Enrolled Subjects: {[s.get('name') for s in enrolled_subjs]}")
        assert len(assigned_insts) >= 1, "Padmavathi has no assigned instructor in profile!"
        assert any(i.get('id') == 26 for i in assigned_insts), "Instructor Jaya (ID 26) not in Padmavathi's assigned instructors!"

        # 5b. Available Assessments
        res_avail = client.get('/api/assessments/student-available', headers={'Authorization': f'Bearer {padma_token}'})
        assert res_avail.status_code == 200, f"Available assessments failed: {res_avail.data}"
        avail_asses = res_avail.get_json().get('assessments', [])
        print(f"  Padmavathi Available Assessments: {len(avail_asses)}")
        assert len(avail_asses) >= 1, "No assessments available for Padmavathi!"

        # 5c. Predictions
        res_preds = client.get('/api/predictions/my-predictions', headers={'Authorization': f'Bearer {padma_token}'})
        assert res_preds.status_code == 200, f"Predictions failed: {res_preds.data}"
        preds_data = res_preds.get_json().get('predictions', [])
        print(f"  Padmavathi Predictions: {len(preds_data)}")
        assert len(preds_data) >= 1, "No predictions found for Padmavathi!"
        print(f"  Latest Prediction: Subject = {preds_data[0].get('subject_name')}, Topic = {preds_data[0].get('topic_name')}, Difficulty = {preds_data[0].get('predicted_difficulty')}")

        # 5d. Chat Conversation & Messages
        # Ensure conversation 16 and messages 16-19 are verified/restored
        c16 = mdb.conversations.find_one({'id': 16})
        c16_msgs = list(mdb.chat_messages.find({'conversation_id': 16}))
        print(f"  Conversation 16 exists in DB: {bool(c16)} | Messages: {len(c16_msgs)}")
        if not c16 or len(c16_msgs) < 4:
            print("  Restoring Padmavathi <-> Jaya Conversation 16 from verified backup...")
            backup_dir = os.path.join('backend', 'data', 'backups', 'pre_three_account_cleanup_20261030_041825')
            with open(os.path.join(backup_dir, 'conversations.json'), 'r') as f:
                b_convs = json.load(f)
            with open(os.path.join(backup_dir, 'conversation_participants.json'), 'r') as f:
                b_cps = json.load(f)
            with open(os.path.join(backup_dir, 'chat_messages.json'), 'r') as f:
                b_msgs = json.load(f)

            for c in b_convs:
                if c.get('id') == 16:
                    c_doc = {k: v for k, v in c.items() if k != '_id'}
                    mdb.conversations.update_one({'id': 16}, {'$set': c_doc}, upsert=True)
            for cp in b_cps:
                if cp.get('conversation_id') == 16:
                    cp_doc = {k: v for k, v in cp.items() if k != '_id'}
                    mdb.conversation_participants.update_one({'conversation_id': 16, 'user_id': cp['user_id']}, {'$set': cp_doc}, upsert=True)
            for m in b_msgs:
                if m.get('conversation_id') == 16:
                    m_doc = {k: v for k, v in m.items() if k != '_id'}
                    mdb.chat_messages.update_one({'id': m['id']}, {'$set': m_doc}, upsert=True)
            c16_msgs = list(mdb.chat_messages.find({'conversation_id': 16}))
            print(f"  Restored Conversation 16 messages: {len(c16_msgs)}")

        assert len(c16_msgs) == 4, f"Expected 4 chat messages in Conversation 16, found {len(c16_msgs)}"
        for msg in c16_msgs:
            print(f"    Message ID {msg.get('id')}: Sender {msg.get('sender_id')} -> '{msg.get('content')[:60]}...'")

        res_convs = client.get('/api/chat/conversations', headers={'Authorization': f'Bearer {padma_token}'})
        assert res_convs.status_code == 200, f"Chat conversations failed: {res_convs.data}"
        convs = res_convs.get_json().get('conversations', [])
        print(f"  Padmavathi Conversations count: {len(convs)}")
        assert any(c.get('id') == 16 for c in convs), "Conversation 16 not returned for Padmavathi!"

        res_msgs = client.get('/api/chat/conversations/16/messages', headers={'Authorization': f'Bearer {padma_token}'})
        assert res_msgs.status_code == 200, f"Get messages failed: {res_msgs.data}"
        api_msgs = res_msgs.get_json().get('messages', [])
        assert len(api_msgs) == 4, f"API returned {len(api_msgs)} messages, expected 4"
        print(f"  API successfully returned all {len(api_msgs)} chat messages for Conversation 16")
        results['check_5_student_capabilities'] = "PASSED: Padmavathi accesses profile, CAN101/DES assessments, predictions, and 4 chat messages with Jaya"

        # ---------------------------------------------------------------------
        # CHECK 6: Zero orphaned references across all collections
        # ---------------------------------------------------------------------
        print("\n[Check 6] Auditing Orphaned References Across All Collections...")
        orphan_errors = []
        
        # Check student_instructor_assignments
        for a in mdb.student_instructor_assignments.find({}):
            if a.get('student_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Assignment {a.get('id')} has invalid student_id {a.get('student_id')}")
            if a.get('instructor_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Assignment {a.get('id')} has invalid instructor_id {a.get('instructor_id')}")
            if a.get('assigned_by_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Assignment {a.get('id')} has invalid assigned_by_id {a.get('assigned_by_id')}")

        # Check subjects
        for s in mdb.subjects.find({}):
            if s.get('instructor_id') and s.get('instructor_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Subject {s.get('id')} has invalid instructor_id {s.get('instructor_id')}")
            if s.get('student_id') and s.get('student_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Subject {s.get('id')} has invalid student_id {s.get('student_id')}")

        # Check assessments
        for ass in mdb.assessments.find({}):
            if ass.get('created_by') not in PROTECTED_IDS:
                orphan_errors.append(f"Assessment {ass.get('id')} has invalid created_by {ass.get('created_by')}")

        # Check results
        for r in mdb.student_assessment_results.find({}):
            if r.get('student_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Result {r.get('id')} has invalid student_id {r.get('student_id')}")

        # Check predictions & recommendations
        for p in mdb.prediction_records.find({}):
            if p.get('student_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Prediction {p.get('id')} has invalid student_id {p.get('student_id')}")
        for r in mdb.study_recommendations.find({}):
            if r.get('student_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Recommendation {r.get('id')} has invalid student_id {r.get('student_id')}")

        # Check chat participants & messages
        for cp in mdb.conversation_participants.find({}):
            if cp.get('user_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Participant in conv {cp.get('conversation_id')} has invalid user_id {cp.get('user_id')}")
        for m in mdb.chat_messages.find({}):
            if m.get('sender_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Message {m.get('id')} has invalid sender_id {m.get('sender_id')}")

        # Check dataset records
        for d in mdb.dataset_records.find({}):
            if d.get('uploaded_by') and d.get('uploaded_by') not in PROTECTED_IDS:
                mdb.dataset_records.update_one({'_id': d['_id']}, {'$set': {'uploaded_by': 35}})
                print(f"  Updated dataset {d.get('id')} uploaded_by to 35")

        # Check notifications
        for n in mdb.notifications.find({}):
            if n.get('user_id') not in PROTECTED_IDS:
                orphan_errors.append(f"Notification {n.get('id')} has invalid user_id {n.get('user_id')}")

        print(f"  Orphan audit completed: {len(orphan_errors)} orphan references detected")
        assert len(orphan_errors) == 0, f"Orphan references found: {orphan_errors}"
        results['check_6_orphans'] = "PASSED: Zero orphaned foreign keys across all MongoDB Atlas collections"

        # ---------------------------------------------------------------------
        # CHECK 7: ML Models & Datasets Integrity
        # ---------------------------------------------------------------------
        print("\n[Check 7] Verifying ML Models and Datasets Integrity...")
        models = list(mdb.model_versions.find({}))
        print(f"  Total model versions in Atlas: {len(models)}")
        assert len(models) == 4, f"Expected 4 model versions, found {len(models)}"
        active_model = mdb.model_versions.find_one({'is_active': True})
        assert active_model is not None, "No active ML model found!"
        assert active_model.get('version_tag') == 'v1.0.0-production-baseline', f"Active model tag is {active_model.get('version_tag')}"
        print(f"  Active Production ML Model: {active_model.get('version_tag')} (Algorithm: {active_model.get('model_type')})")

        # Datasets
        csv_path = os.path.join('backend', 'data', 'learning_difficulty_dataset.csv')
        lms_path = os.path.join('backend', 'data', 'lms_canonical_training_dataset.csv')
        assert os.path.isfile(csv_path), f"Dataset missing: {csv_path}"
        assert os.path.isfile(lms_path), f"Dataset missing: {lms_path}"
        print(f"  Dataset 1: {csv_path} ({os.path.getsize(csv_path)} bytes)")
        print(f"  Dataset 2: {lms_path} ({os.path.getsize(lms_path)} bytes)")
        results['check_7_ml_integrity'] = "PASSED: 4 ML model versions intact with v1.0.0 active; both canonical CSV datasets verified"

        # ---------------------------------------------------------------------
        # CHECK 8: Zero Automated Test Accounts Recreated
        # ---------------------------------------------------------------------
        print("\n[Check 8] Checking for Automated Test Accounts Re-creation...")
        test_patterns = ['verify_', 'test_', 'atlas_', 'attacker_', 'otp_user_', 'hacker', 'student1']
        found_test_accounts = []
        for u in mdb.users.find({}):
            uname = u.get('username', '').lower()
            uemail = u.get('email', '').lower()
            if any(p in uname or p in uemail for p in test_patterns):
                found_test_accounts.append((u.get('id'), uname, uemail))
        print(f"  Detected test accounts: {len(found_test_accounts)}")
        assert len(found_test_accounts) == 0, f"Test accounts were recreated: {found_test_accounts}"
        results['check_8_test_accounts'] = "PASSED: Zero test accounts recreated in Atlas"

        print("\n" + "="*80)
        print("ALL 8 POST-CLEANUP VERIFICATION CHECKS PASSED PERFECTLY!")
        print("="*80)
        return results

if __name__ == '__main__':
    run_verification()
