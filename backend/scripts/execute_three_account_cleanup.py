import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import json
from datetime import datetime
from backend.app import create_app
from backend.database.mongo import MongoManager

PROTECTED_IDS = {8, 26, 35}

def run_cleanup():
    app = create_app()
    with app.app_context():
        mdb = MongoManager.get_instance().db
        print("\n" + "="*80)
        print("EDUPREDICT AI — THREE-ACCOUNT MONGODB ATLAS PERMANENT CLEANUP")
        print("="*80)
        print(f"Connected Database: {mdb.name}")
        print(f"Timestamp: {datetime.utcnow().isoformat()} UTC")

        # ---------------------------------------------------------------------
        # STEP 1: PRE-EXECUTION VALIDATION
        # ---------------------------------------------------------------------
        print("\n[Step 1] Validating pre-cleanup state...")
        all_users = list(mdb.users.find({}))
        user_ids = {u['id'] for u in all_users if 'id' in u}
        print(f"  Current total user accounts: {len(all_users)}")

        # Check protected accounts exist
        for pid, expected_role, expected_name in [
            (8, 'student', 'Padmavathi 2005'),
            (26, 'instructor', 'Jaya'),
            (35, 'admin', 'Sai Nikhil Kotha')
        ]:
            user_doc = mdb.users.find_one({'id': pid})
            if not user_doc:
                raise RuntimeError(f"ABORT: Protected User ID {pid} ({expected_name}) not found in database!")
            if user_doc.get('role') != expected_role:
                raise RuntimeError(f"ABORT: User ID {pid} role is '{user_doc.get('role')}', expected '{expected_role}'!")
            print(f"  Verified protected account: ID {pid} ({user_doc.get('full_name')}) - Role: {user_doc.get('role')}")

        # Verify backup directory exists and has files
        backup_dir = os.path.join('backend', 'data', 'backups', 'pre_three_account_cleanup_20261030_041825')
        manifest_path = os.path.join(backup_dir, 'backup_manifest.json')
        if not os.path.isfile(manifest_path):
            raise RuntimeError(f"ABORT: Backup manifest not found at {manifest_path}!")
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
        print(f"  Verified pre-cleanup backup manifest ({manifest.get('total_documents')} docs across {len(manifest.get('collections', {}))} collections)")

        # Target accounts to delete
        delete_users = [u for u in all_users if u.get('id') not in PROTECTED_IDS]
        del_ids = [u['id'] for u in delete_users]
        del_emails = [u['email'] for u in delete_users if u.get('email')]
        print(f"  Accounts targeted for permanent deletion: {len(del_ids)}")
        if len(del_ids) != 43:
            print(f"  WARNING: Expected 43 accounts for deletion, found {len(del_ids)}")
            if len(del_ids) == 0:
                print("  Cleanup already completed! Proceeding to post-verification.")
                return

        # ---------------------------------------------------------------------
        # STEP 2: UPDATE ASSIGNMENT ID 2 (Padmavathi <-> Jaya)
        # ---------------------------------------------------------------------
        print("\n[Step 2] Updating Assignment ID 2 (Audit Preservation & Active Administration)...")
        assign_2 = mdb.student_instructor_assignments.find_one({'id': 2})
        if assign_2:
            orig_notes = assign_2.get('notes', '')
            audit_note_suffix = " | Originally provisioned by System Administrator (ID 1). Current active administration under Sai Nikhil Kotha (ID 35)."
            new_notes = orig_notes if audit_note_suffix in orig_notes else orig_notes + audit_note_suffix
            
            res_upd = mdb.student_instructor_assignments.update_one(
                {'id': 2},
                {
                    '$set': {
                        'assigned_by_id': 35,
                        'original_assigned_by_id': 1,
                        'notes': new_notes,
                        'updated_at': datetime.utcnow().isoformat()
                    }
                }
            )
            print(f"  Updated Assignment 2: assigned_by_id=35, original_assigned_by_id=1, modified_count={res_upd.modified_count}")
        else:
            print("  Assignment 2 not found! Checking if student 8 and instructor 26 assignment exists...")
            assign_pj = mdb.student_instructor_assignments.find_one({'student_id': 8, 'instructor_id': 26})
            if assign_pj:
                mdb.student_instructor_assignments.update_one(
                    {'_id': assign_pj['_id']},
                    {
                        '$set': {
                            'assigned_by_id': 35,
                            'original_assigned_by_id': assign_pj.get('assigned_by_id', 1),
                            'notes': assign_pj.get('notes', '') + " | Active admin: Sai Nikhil Kotha (ID 35)",
                            'updated_at': datetime.utcnow().isoformat()
                        }
                    }
                )
                print(f"  Updated Padma-Jaya assignment: {assign_pj.get('_id')}")

        # ---------------------------------------------------------------------
        # STEP 3: PURGE DEPENDENT RECORDS FOR DELETED ACCOUNTS
        # ---------------------------------------------------------------------
        print("\n[Step 3] Purging dependent demo and test records...")
        metrics = {}

        # 1. Assignments involving deleted users (Assignment 1 Alex <-> Sarah)
        res = mdb.student_instructor_assignments.delete_many({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        })
        metrics['student_instructor_assignments_deleted'] = res.deleted_count
        print(f"  Deleted student_instructor_assignments: {res.deleted_count}")

        # 2. Subjects belonging to deleted users
        del_subj_docs = list(mdb.subjects.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        }))
        del_subj_ids = [s['id'] for s in del_subj_docs]
        res = mdb.subjects.delete_many({'id': {'$in': del_subj_ids}})
        metrics['subjects_deleted'] = res.deleted_count
        print(f"  Deleted subjects: {res.deleted_count}")

        # 3. Topics under deleted subjects
        res = mdb.topics.delete_many({'subject_id': {'$in': del_subj_ids}})
        metrics['topics_deleted'] = res.deleted_count
        print(f"  Deleted topics: {res.deleted_count}")

        # 4. Topic materials uploaded by deleted users or under deleted subjects/topics
        res = mdb.topic_materials.delete_many({
            '$or': [
                {'uploaded_by': {'$in': del_ids}},
                {'subject_id': {'$in': del_subj_ids}}
            ]
        })
        metrics['topic_materials_deleted'] = res.deleted_count
        print(f"  Deleted topic_materials: {res.deleted_count}")

        # 5. Assessments created by deleted users or under deleted subjects
        del_ass_docs = list(mdb.assessments.find({
            '$or': [
                {'created_by': {'$in': del_ids}},
                {'subject_id': {'$in': del_subj_ids}}
            ]
        }))
        del_ass_ids = [a['id'] for a in del_ass_docs]
        res = mdb.assessments.delete_many({'id': {'$in': del_ass_ids}})
        metrics['assessments_deleted'] = res.deleted_count
        print(f"  Deleted assessments: {res.deleted_count}")

        # 6. Student assessment results for deleted students or deleted assessments
        res = mdb.student_assessment_results.delete_many({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'assessment_id': {'$in': del_ass_ids}}
            ]
        })
        metrics['student_assessment_results_deleted'] = res.deleted_count
        print(f"  Deleted student_assessment_results: {res.deleted_count}")

        # 7. Practice quiz attempts and sessions for deleted students
        res_att = mdb.practice_quiz_attempts.delete_many({'student_id': {'$in': del_ids}})
        res_sess = mdb.practice_quiz_sessions.delete_many({'student_id': {'$in': del_ids}})
        metrics['practice_quiz_attempts_deleted'] = res_att.deleted_count
        metrics['practice_quiz_sessions_deleted'] = res_sess.deleted_count
        print(f"  Deleted practice_quiz_attempts: {res_att.deleted_count}")
        print(f"  Deleted practice_quiz_sessions: {res_sess.deleted_count}")

        # 8. Prediction records and study recommendations for deleted students
        res_pred = mdb.prediction_records.delete_many({'student_id': {'$in': del_ids}})
        res_recom = mdb.study_recommendations.delete_many({'student_id': {'$in': del_ids}})
        metrics['prediction_records_deleted'] = res_pred.deleted_count
        metrics['study_recommendations_deleted'] = res_recom.deleted_count
        print(f"  Deleted prediction_records: {res_pred.deleted_count}")
        print(f"  Deleted study_recommendations: {res_recom.deleted_count}")

        # 9. Conversations, participants, and chat messages for deleted users
        # Identify conversations where deleted users are participants
        del_cps = list(mdb.conversation_participants.find({'user_id': {'$in': del_ids}}))
        del_conv_ids = list({cp['conversation_id'] for cp in del_cps})
        
        # Ensure we NEVER delete conversation 20 (Padmavathi & Jaya)
        del_conv_ids = [c for c in del_conv_ids if c != 20]
        
        res_cp = mdb.conversation_participants.delete_many({'user_id': {'$in': del_ids}})
        res_conv = mdb.conversations.delete_many({'id': {'$in': del_conv_ids}})
        res_msg = mdb.chat_messages.delete_many({
            '$or': [
                {'sender_id': {'$in': del_ids}},
                {'conversation_id': {'$in': del_conv_ids}}
            ]
        })
        metrics['conversation_participants_deleted'] = res_cp.deleted_count
        metrics['conversations_deleted'] = res_conv.deleted_count
        metrics['chat_messages_deleted'] = res_msg.deleted_count
        print(f"  Deleted conversation_participants: {res_cp.deleted_count}")
        print(f"  Deleted conversations: {res_conv.deleted_count}")
        print(f"  Deleted chat_messages: {res_msg.deleted_count}")

        # 10. Notifications for deleted users
        res_notif = mdb.notifications.delete_many({'user_id': {'$in': del_ids}})
        metrics['notifications_deleted'] = res_notif.deleted_count
        print(f"  Deleted notifications: {res_notif.deleted_count}")

        # 11. Password reset OTPs for deleted users
        res_otps = mdb.password_reset_otps.delete_many({
            '$or': [
                {'user_id': {'$in': del_ids}},
                {'email': {'$in': del_emails}}
            ]
        })
        metrics['password_reset_otps_deleted'] = res_otps.deleted_count
        print(f"  Deleted password_reset_otps: {res_otps.deleted_count}")

        # 12. Instructor alerts and alert follow-ups
        del_alert_docs = list(mdb.instructor_alerts.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        }))
        del_alert_ids = [a['id'] for a in del_alert_docs]
        res_alerts = mdb.instructor_alerts.delete_many({'id': {'$in': del_alert_ids}})
        res_followups = mdb.alert_follow_ups.delete_many({
            '$or': [
                {'instructor_id': {'$in': del_ids}},
                {'alert_id': {'$in': del_alert_ids}}
            ]
        })
        metrics['instructor_alerts_deleted'] = res_alerts.deleted_count
        metrics['alert_follow_ups_deleted'] = res_followups.deleted_count
        print(f"  Deleted instructor_alerts: {res_alerts.deleted_count}")
        print(f"  Deleted alert_follow_ups: {res_followups.deleted_count}")

        # ---------------------------------------------------------------------
        # STEP 4: PERMANENT USER ACCOUNTS PURGE (Keep ONLY 8, 26, 35)
        # ---------------------------------------------------------------------
        print("\n[Step 4] Permanently deleting 43 user accounts...")
        res_users = mdb.users.delete_many({'id': {'$nin': list(PROTECTED_IDS)}})
        metrics['users_deleted'] = res_users.deleted_count
        print(f"  Deleted users: {res_users.deleted_count}")

        # ---------------------------------------------------------------------
        # STEP 5: POST-CLEANUP VALIDATION & INTEGRITY CONFIRMATION
        # ---------------------------------------------------------------------
        print("\n[Step 5] Validating post-cleanup database integrity...")
        remaining_users = list(mdb.users.find({}, {'password_hash': 0}))
        print(f"  Remaining users count: {len(remaining_users)}")
        assert len(remaining_users) == 3, f"Expected exactly 3 users, found {len(remaining_users)}!"
        
        remaining_ids = {u['id'] for u in remaining_users}
        assert remaining_ids == PROTECTED_IDS, f"Remaining user IDs {remaining_ids} != {PROTECTED_IDS}!"

        for u in remaining_users:
            print(f"    - ID {u.get('id')}: {u.get('full_name')} ({u.get('email')}) | Role: {u.get('role')}")

        # Verify preserved records
        # 1. Assignment 2
        a2 = mdb.student_instructor_assignments.find_one({'id': 2})
        assert a2 is not None, "Assignment 2 was lost!"
        assert a2.get('student_id') == 8, "Assignment 2 student_id corrupted!"
        assert a2.get('instructor_id') == 26, "Assignment 2 instructor_id corrupted!"
        assert a2.get('assigned_by_id') == 35, "Assignment 2 assigned_by_id not set to 35!"
        assert a2.get('original_assigned_by_id') == 1, "Assignment 2 original_assigned_by_id not preserved!"
        print(f"  [Verified] Assignment 2 preserved: Student 8 <-> Instructor 26, Admin 35, Creator 1")

        # 2. Jaya's Subject and Topic
        jaya_subjs = list(mdb.subjects.find({'instructor_id': 26}))
        print(f"  [Verified] Jaya's subjects count: {len(jaya_subjs)}")
        for s in jaya_subjs:
            topics = list(mdb.topics.find({'subject_id': s['id']}))
            print(f"    Subject ID {s['id']}: {s.get('code')} - {s.get('name')} | Topics: {[t['name'] for t in topics]}")

        # 3. Jaya's Assessments
        jaya_asses = list(mdb.assessments.find({'created_by': 26}))
        print(f"  [Verified] Jaya's assessments count: {len(jaya_asses)}")
        for a in jaya_asses:
            print(f"    Assessment ID {a['id']}: {a.get('title')}")

        # 4. Padmavathi's Results & Predictions
        padma_res = list(mdb.student_assessment_results.find({'student_id': 8}))
        padma_preds = list(mdb.prediction_records.find({'student_id': 8}))
        padma_recoms = list(mdb.study_recommendations.find({'student_id': 8}))
        print(f"  [Verified] Padmavathi's submissions: {len(padma_res)}")
        print(f"  [Verified] Padmavathi's predictions: {len(padma_preds)}")
        print(f"  [Verified] Padmavathi's recommendations: {len(padma_recoms)}")

        # 5. Conversation & Chat Messages
        conv_20 = mdb.conversations.find_one({'id': 20})
        conv_msgs = list(mdb.chat_messages.find({'conversation_id': 20}))
        print(f"  [Verified] Conversation 20 exists: {bool(conv_20)} | Messages: {len(conv_msgs)}")

        # 6. ML Model Versions & Datasets
        models = list(mdb.model_versions.find({}))
        print(f"  [Verified] Model versions: {len(models)} (Active: {[m['version_tag'] for m in models if m.get('is_active')]})")
        assert len(models) >= 1, "ML model versions lost!"

        # Save execution log
        log_path = os.path.join(backup_dir, 'execution_results.json')
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump({
                'completed_at': datetime.utcnow().isoformat(),
                'metrics': metrics,
                'remaining_users': [
                    {'id': u['id'], 'name': u.get('full_name'), 'role': u.get('role'), 'email': u.get('email')}
                    for u in remaining_users
                ],
                'preserved_assignment_2': {
                    'id': a2.get('id'),
                    'student_id': a2.get('student_id'),
                    'instructor_id': a2.get('instructor_id'),
                    'assigned_by_id': a2.get('assigned_by_id'),
                    'original_assigned_by_id': a2.get('original_assigned_by_id'),
                    'notes': a2.get('notes')
                }
            }, f, indent=2)
        print(f"\nExecution results saved to: {log_path}")
        print("\n" + "="*80)
        print("THREE-ACCOUNT CLEANUP SUCCESSFULLY COMPLETED!")
        print("="*80)

if __name__ == '__main__':
    run_cleanup()
