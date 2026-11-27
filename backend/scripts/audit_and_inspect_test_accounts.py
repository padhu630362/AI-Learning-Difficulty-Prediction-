import os
import json
from datetime import datetime
from backend.app import create_app
from backend.extensions import db

def run_deep_dependency_audit():
    app = create_app()
    with app.app_context():
        from backend.database.mongo import MongoManager
        mdb = MongoManager.get_instance().db
        collections = mdb.list_collection_names()
        print(f"Connected to MongoDB Atlas database: '{mdb.name}'")
        print(f"Collections present ({len(collections)}): {collections}")

        # 1. Verify backup file
        backup_path = os.path.join('backend', 'data', 'backups', 'automated_test_accounts_backup.json')
        backup_exists = os.path.exists(backup_path)
        backup_valid = False
        backup_accounts = []
        if backup_exists:
            with open(backup_path, 'r', encoding='utf-8') as f:
                backup_raw = json.load(f)
            backup_accounts = backup_raw.get('accounts', backup_raw) if isinstance(backup_raw, dict) else backup_raw
            backup_valid = len(backup_accounts) == 33
            file_size = os.path.getsize(backup_path)
            print(f"\n[Backup Verification]")
            print(f"  Path: {backup_path}")
            print(f"  File size: {file_size} bytes")
            print(f"  Account count in backup: {len(backup_accounts)}")
            print(f"  Backup valid: {backup_valid}")
        else:
            print("\n[Backup Verification] ERROR: Backup file not found!")

        # 2. Get all users from Atlas
        all_users = list(mdb.users.find({}, {'password_hash': 0}))
        print(f"\n[Atlas Users Inventory] Total users in database: {len(all_users)}")

        backup_ids = {u['user']['id'] for u in backup_accounts if 'user' in u and 'id' in u['user']}
        print(f"  Backup loaded {len(backup_ids)} distinct account IDs: {sorted(list(backup_ids))}")
        
        # Categorize accounts
        test_accounts = []
        legitimate_accounts = []

        for u in all_users:
            uid = u.get('id')
            uname = u.get('username', '')
            email = u.get('email', '')
            
            # Check if this user is one of the 33 backup test accounts
            if uid in backup_ids or uname.startswith(('verify_student_', 'otp_user_', 'route_student_', 'test_inst_', 'test_stu_')) or 'student1@test.com' in email or 'student2@test.com' in email or 'admin@test.com' in email or 'instructor@test.com' in email or 'instructor2@test.com' in email:
                test_accounts.append(u)
            else:
                legitimate_accounts.append(u)

        print(f"  Legitimate accounts: {len(legitimate_accounts)}")
        print(f"  Identified test accounts: {len(test_accounts)}")

        print("\n--- LEGITIMATE ACCOUNTS (MUST NEVER BE TOUCHED) ---")
        for lu in sorted(legitimate_accounts, key=lambda x: x.get('id', 0)):
            print(f"  ID: {lu.get('id'):<3} | Role: {lu.get('role'):<10} | Name: {lu.get('full_name'):<25} | Email: {lu.get('email'):<35} | Username: {lu.get('username')}")

        print(f"\n--- IDENTIFIED AUTOMATED TEST ACCOUNTS ({len(test_accounts)}) ---")
        
        # Check dependencies for each test account across all collections
        test_account_dependencies = []

        for tu in sorted(test_accounts, key=lambda x: x.get('id', 0)):
            uid = tu.get('id')
            dep_report = {
                'id': uid,
                'username': tu.get('username'),
                'email': tu.get('email'),
                'role': tu.get('role'),
                'created_at': str(tu.get('created_at')),
                'assignments': 0,
                'subjects': 0,
                'materials': 0,
                'submissions': 0,
                'practice_attempts': 0,
                'practice_sessions': 0,
                'predictions': 0,
                'recommendations': 0,
                'conversations': 0,
                'messages': 0,
                'notifications': 0,
                'otps': 0,
                'alerts': 0,
                'has_dependencies': False,
                'details': []
            }

            # Check assignments
            assign_count = mdb.student_instructor_assignments.count_documents({
                '$or': [{'student_id': uid}, {'instructor_id': uid}, {'assigned_by_id': uid}]
            })
            dep_report['assignments'] = assign_count

            # Check subjects
            subj_count = mdb.subjects.count_documents({
                '$or': [{'student_id': uid}, {'instructor_id': uid}]
            })
            dep_report['subjects'] = subj_count

            # Check materials
            mat_count = mdb.topic_materials.count_documents({'uploaded_by': uid})
            dep_report['materials'] = mat_count

            # Check assessment results
            res_count = mdb.student_assessment_results.count_documents({'student_id': uid})
            dep_report['submissions'] = res_count

            # Check practice quiz attempts
            pq_count = mdb.practice_quiz_attempts.count_documents({'student_id': uid})
            dep_report['practice_attempts'] = pq_count

            # Check practice quiz sessions
            pqs_count = mdb.practice_quiz_sessions.count_documents({'student_id': uid})
            dep_report['practice_sessions'] = pqs_count

            # Check predictions
            pred_count = mdb.prediction_records.count_documents({'student_id': uid})
            dep_report['predictions'] = pred_count

            # Check recommendations
            rec_count = mdb.study_recommendations.count_documents({'student_id': uid})
            dep_report['recommendations'] = rec_count

            # Check conversation participation
            cp_count = mdb.conversation_participants.count_documents({'user_id': uid})
            dep_report['conversations'] = cp_count

            # Check chat messages
            msg_count = mdb.chat_messages.count_documents({'sender_id': uid})
            dep_report['messages'] = msg_count

            # Check notifications
            notif_count = mdb.notifications.count_documents({'user_id': uid})
            dep_report['notifications'] = notif_count

            # Check OTPs
            otp_count = mdb.password_reset_otps.count_documents({
                '$or': [{'user_id': uid}, {'email': tu.get('email')}]
            })
            dep_report['otps'] = otp_count

            # Check alerts
            alert_count = mdb.instructor_alerts.count_documents({
                '$or': [{'student_id': uid}, {'instructor_id': uid}]
            })
            dep_report['alerts'] = alert_count

            total_deps = (assign_count + subj_count + mat_count + res_count + 
                          pq_count + pqs_count + pred_count + rec_count + 
                          cp_count + msg_count + notif_count + alert_count)
            # Notice: otps are transient recovery tokens created during OTP test
            if total_deps > 0:
                dep_report['has_dependencies'] = True
                dep_report['details'].append(f"deps={total_deps} (assign:{assign_count}, subj:{subj_count}, res:{res_count}, pq:{pq_count}, cp:{cp_count}, msg:{msg_count}, notif:{notif_count})")

            test_account_dependencies.append(dep_report)

            flag = " [!] HAS DATA" if dep_report['has_dependencies'] else " [OK] 0 DATA"
            print(f"  ID: {uid:<3} | {tu.get('role'):<10} | {tu.get('username'):<28} | {tu.get('email'):<35} | {flag} (otps: {otp_count}, notifs: {notif_count})")

        # 3. Identify academic records created by the Phase 18 Final Verification Scenario
        print("\n" + "="*80)
        print("PHASE 18 FINAL VERIFICATION SCENARIO CREATED RECORDS (REPORT ONLY - PRESERVE)")
        print("="*80)
        
        # Assessments
        des_assessments = list(mdb.assessments.find({'topic_id': 31}))
        print(f"\n[DES Assessments on Topic 31 (DES)] Count: {len(des_assessments)}")
        for a in des_assessments:
            print(f"  Assessment ID: {a.get('id')} | Title: '{a.get('title')}' | Type: {a.get('assessment_type')} | Created by: User {a.get('created_by')} | Date: {a.get('assessment_date')}")

        # Submissions
        des_submissions = list(mdb.student_assessment_results.find({'student_id': 8}))
        print(f"\n[Padmavathi (ID 8) Submissions] Count: {len(des_submissions)}")
        for s in des_submissions:
            print(f"  Result ID: {s.get('id')} | Assessment ID: {s.get('assessment_id')} | Marks: {s.get('marks_obtained')} ({s.get('percentage')}%) | Status: {s.get('completion_status')} | Date: {s.get('created_at')}")

        # Predictions
        padma_preds = list(mdb.prediction_records.find({'student_id': 8, 'topic_id': 31}))
        print(f"\n[Padmavathi (ID 8) Predictions on Topic 31] Count: {len(padma_preds)}")
        for p in padma_preds:
            print(f"  Prediction ID: {p.get('id')} | Difficulty: {p.get('predicted_difficulty')} | Model: {p.get('model_version')} | Date: {p.get('created_at')}")

        # Recommendations
        padma_recs = list(mdb.study_recommendations.find({'student_id': 8, 'topic_id': 31}))
        print(f"\n[Padmavathi (ID 8) Recommendations on Topic 31] Count: {len(padma_recs)}")
        for r in padma_recs:
            print(f"  Recommendation ID: {r.get('id')} | Priority: {r.get('priority')} | Action: '{r.get('suggested_action')[:60]}...' | Date: {r.get('created_at')}")

        # Student Instructor Assignment between Padmavathi (8) and Jaya (26)
        jaya_padma_assign = list(mdb.student_instructor_assignments.find({'student_id': 8, 'instructor_id': 26}))
        print(f"\n[Jaya (26) -> Padmavathi (8) Assignments] Count: {len(jaya_padma_assign)}")
        for a in jaya_padma_assign:
            print(f"  Assignment ID: {a.get('id')} | Student: {a.get('student_id')} | Instructor: {a.get('instructor_id')} | Assigned by: {a.get('assigned_by_id')} | Date: {a.get('created_at')}")

        # Chat messages between Padmavathi (8) and Jaya (26)
        padma_jaya_cp = list(mdb.conversation_participants.find({'user_id': {'$in': [8, 26]}}))
        conv_ids = set()
        for cp in padma_jaya_cp:
            conv_ids.add(cp.get('conversation_id'))
        
        chat_msgs = list(mdb.chat_messages.find({'conversation_id': {'$in': list(conv_ids)}}))
        print(f"\n[Padmavathi & Jaya Chat Messages] Count: {len(chat_msgs)}")
        for m in chat_msgs:
            sender = "Padmavathi (Student)" if m.get('sender_id') == 8 else ("Jaya (Instructor)" if m.get('sender_id') == 26 else f"User {m.get('sender_id')}")
            print(f"  Msg ID: {m.get('id')} | Sender: {sender} | Content: '{m.get('content')[:55]}...' | Date: {m.get('created_at')}")

        # Notifications for Padmavathi (8) and Jaya (26)
        padma_jaya_notifs = list(mdb.notifications.find({'user_id': {'$in': [8, 26]}}))
        print(f"\n[Padmavathi & Jaya Notifications] Count: {len(padma_jaya_notifs)}")
        for n in padma_jaya_notifs:
            user_label = "Padmavathi" if n.get('user_id') == 8 else "Jaya"
            print(f"  Notif ID: {n.get('id')} | Recipient: {user_label} | Title: '{n.get('title')}' | Date: {n.get('created_at')}")

if __name__ == '__main__':
    run_deep_dependency_audit()
