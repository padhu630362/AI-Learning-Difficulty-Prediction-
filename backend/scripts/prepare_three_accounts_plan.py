import os
import json
from datetime import datetime
from backend.app import create_app
from backend.database.mongo import MongoManager

def prepare_plan():
    app = create_app()
    with app.app_context():
        mdb = MongoManager.get_instance().db
        collections = mdb.list_collection_names()
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        backup_dir = os.path.join('backend', 'data', 'backups', f'pre_three_account_cleanup_{timestamp}')
        os.makedirs(backup_dir, exist_ok=True)

        print("\n" + "="*80)
        print("EDUPREDICT AI — COMPREHENSIVE BACKUP & THREE-ACCOUNT PLAN AUDIT")
        print("="*80)
        print(f"Database: {mdb.name}")
        print(f"Backup target directory: {backup_dir}")

        # ---------------------------------------------------------------------
        # 1. Back up all collections to disk
        # ---------------------------------------------------------------------
        total_backed_up_docs = 0
        backup_manifest = {}
        for coll_name in collections:
            docs = list(mdb[coll_name].find({}))
            # Serialize datetimes and ObjectIds
            def json_serializer(o):
                if isinstance(o, datetime):
                    return o.isoformat()
                return str(o)
            
            coll_file = os.path.join(backup_dir, f"{coll_name}.json")
            with open(coll_file, 'w', encoding='utf-8') as f:
                json.dump(docs, f, default=json_serializer, indent=2)
            
            file_size = os.path.getsize(coll_file)
            total_backed_up_docs += len(docs)
            backup_manifest[coll_name] = {
                'count': len(docs),
                'size_bytes': file_size,
                'file': f"{coll_name}.json"
            }
            print(f"  Backed up '{coll_name}': {len(docs)} documents ({file_size} bytes)")

        # Save manifest
        manifest_path = os.path.join(backup_dir, "backup_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump({
                'created_at': datetime.utcnow().isoformat(),
                'database': mdb.name,
                'total_documents': total_backed_up_docs,
                'collections': backup_manifest
            }, f, indent=2)

        print(f"\n[Backup Complete] {total_backed_up_docs} documents backed up across {len(collections)} collections.")

        # ---------------------------------------------------------------------
        # 2. Inspect the Three Protected Accounts
        # ---------------------------------------------------------------------
        print("\n" + "="*80)
        print("PROTECTED ACCOUNTS VERIFICATION")
        print("="*80)
        
        protected_ids = {8, 26, 35}
        protected_accounts = {}
        
        for uid in [8, 26, 35]:
            doc = mdb.users.find_one({'id': uid})
            if not doc:
                print(f"CRITICAL ERROR: Protected account User ID {uid} does not exist!")
            else:
                protected_accounts[uid] = doc
                print(f"  User ID {doc.get('id')}:")
                print(f"    Name: {doc.get('full_name')}")
                print(f"    Email: {doc.get('email')}")
                print(f"    Username: {doc.get('username')}")
                print(f"    Role: {doc.get('role')}")
                print(f"    is_active: {doc.get('is_active')}")
                print(f"    google_id: {bool(doc.get('google_id'))}")
                print(f"    has_password: {bool(doc.get('password_hash'))}")
                print(f"    auth_provider: {doc.get('auth_provider')}")

        # Check Sai Nikhil Kotha's admin permissions
        sai = protected_accounts.get(35)
        if sai:
            assert sai.get('role') == 'admin', "Sai Nikhil Kotha is not role 'admin'!"
            assert sai.get('is_active') in [True, 1], "Sai Nikhil Kotha account is inactive!"
            print(f"\n  [Verified] Sai Nikhil Kotha has verified role='admin' and is_active=True.")

        # ---------------------------------------------------------------------
        # 3. Identify All Accounts Scheduled for Deletion
        # ---------------------------------------------------------------------
        all_users = list(mdb.users.find({}, {'password_hash': 0}))
        users_to_delete = [u for u in all_users if u.get('id') not in protected_ids]

        print(f"\nTotal users in Atlas: {len(all_users)}")
        print(f"Protected users to keep: {len(protected_accounts)} (IDs: {list(protected_ids)})")
        print(f"Accounts scheduled for deletion: {len(users_to_delete)}")

        # ---------------------------------------------------------------------
        # 4. Dependency Analysis for Accounts Scheduled for Deletion
        # ---------------------------------------------------------------------
        del_ids = [u.get('id') for u in users_to_delete]

        print("\n" + "="*80)
        print("DEPENDENCY AUDIT FOR ACCOUNTS SCHEDULED FOR DELETION")
        print("="*80)

        # 1. student_instructor_assignments
        del_assignments = list(mdb.student_instructor_assignments.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        }))
        # Also check assignments assigned_by_id
        assigned_by_del = list(mdb.student_instructor_assignments.find({
            'assigned_by_id': {'$in': del_ids}
        }))
        print(f"  student_instructor_assignments to delete (student or instructor is deleted user): {len(del_assignments)}")
        print(f"  assignments where assigned_by_id is deleted user (e.g. User 1): {len(assigned_by_del)}")
        for a in assigned_by_del:
            print(f"    Assignment ID {a.get('id')}: student={a.get('student_id')}, instructor={a.get('instructor_id')}, assigned_by={a.get('assigned_by_id')}")

        # 2. subjects
        del_subjects = list(mdb.subjects.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        }))
        del_subj_ids = [s.get('id') for s in del_subjects]
        print(f"  subjects belonging to deleted users: {len(del_subjects)}")
        for s in del_subjects:
            print(f"    Subject ID {s.get('id')}: code={s.get('code')}, name='{s.get('name')}', instructor_id={s.get('instructor_id')}, student_id={s.get('student_id')}")

        # 3. topics under deleted subjects
        del_topics = list(mdb.topics.find({'subject_id': {'$in': del_subj_ids}}))
        del_topic_ids = [t.get('id') for t in del_topics]
        print(f"  topics under deleted subjects: {len(del_topics)}")

        # 4. topic_materials
        del_materials = list(mdb.topic_materials.find({
            '$or': [
                {'uploaded_by': {'$in': del_ids}},
                {'topic_id': {'$in': del_topic_ids}}
            ]
        }))
        print(f"  topic_materials uploaded by deleted users or under deleted topics: {len(del_materials)}")

        # 5. assessments
        del_assessments = list(mdb.assessments.find({
            '$or': [
                {'created_by': {'$in': del_ids}},
                {'subject_id': {'$in': del_subj_ids}}
            ]
        }))
        del_ass_ids = [a.get('id') for a in del_assessments]
        print(f"  assessments created by deleted users or under deleted subjects: {len(del_assessments)}")
        for a in del_assessments:
            print(f"    Assessment ID {a.get('id')}: title='{a.get('title')}', created_by={a.get('created_by')}, subject_id={a.get('subject_id')}")

        # 6. student_assessment_results
        del_results = list(mdb.student_assessment_results.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'assessment_id': {'$in': del_ass_ids}}
            ]
        }))
        print(f"  student_assessment_results for deleted students or deleted assessments: {len(del_results)}")

        # 7. practice_quiz_attempts & sessions
        del_pq_attempts = list(mdb.practice_quiz_attempts.find({'student_id': {'$in': del_ids}}))
        del_pq_sessions = list(mdb.practice_quiz_sessions.find({'student_id': {'$in': del_ids}}))
        print(f"  practice_quiz_attempts for deleted students: {len(del_pq_attempts)}")
        print(f"  practice_quiz_sessions for deleted students: {len(del_pq_sessions)}")

        # 8. prediction_records & study_recommendations
        del_predictions = list(mdb.prediction_records.find({'student_id': {'$in': del_ids}}))
        del_recommendations = list(mdb.study_recommendations.find({'student_id': {'$in': del_ids}}))
        print(f"  prediction_records for deleted students: {len(del_predictions)}")
        print(f"  study_recommendations for deleted students: {len(del_recommendations)}")

        # 9. conversation_participants, conversations, chat_messages
        del_cp = list(mdb.conversation_participants.find({'user_id': {'$in': del_ids}}))
        del_cp_conv_ids = list({cp.get('conversation_id') for cp in del_cp})
        del_messages = list(mdb.chat_messages.find({
            '$or': [
                {'sender_id': {'$in': del_ids}},
                {'conversation_id': {'$in': del_cp_conv_ids}}
            ]
        }))
        print(f"  conversation_participants for deleted users: {len(del_cp)}")
        print(f"  conversations involving deleted users: {len(del_cp_conv_ids)}")
        print(f"  chat_messages sent by or in conversations of deleted users: {len(del_messages)}")

        # 10. notifications
        del_notifs = list(mdb.notifications.find({'user_id': {'$in': del_ids}}))
        print(f"  notifications for deleted users: {len(del_notifs)}")

        # 11. password_reset_otps
        del_otps = list(mdb.password_reset_otps.find({
            '$or': [
                {'user_id': {'$in': del_ids}},
                {'email': {'$in': [u.get('email') for u in users_to_delete if u.get('email')]}}
            ]
        }))
        print(f"  password_reset_otps for deleted users: {len(del_otps)}")

        # 12. instructor_alerts & alert_follow_ups
        del_alerts = list(mdb.instructor_alerts.find({
            '$or': [
                {'student_id': {'$in': del_ids}},
                {'instructor_id': {'$in': del_ids}}
            ]
        }))
        del_alert_ids = [a.get('id') for a in del_alerts]
        del_followups = list(mdb.alert_follow_ups.find({
            '$or': [
                {'instructor_id': {'$in': del_ids}},
                {'alert_id': {'$in': del_alert_ids}}
            ]
        }))
        print(f"  instructor_alerts for deleted users: {len(del_alerts)}")
        print(f"  alert_follow_ups for deleted users: {len(del_followups)}")

        # ---------------------------------------------------------------------
        # 5. Protected Records Verification (Padmavathi & Jaya & Sai Nikhil)
        # ---------------------------------------------------------------------
        print("\n" + "="*80)
        print("PROTECTED ACADEMIC RECORDS PRESERVATION CHECK")
        print("="*80)

        # Padmavathi - Jaya assignment
        padma_jaya_assign = list(mdb.student_instructor_assignments.find({'student_id': 8, 'instructor_id': 26}))
        print(f"  Padmavathi (8) & Jaya (26) Assignments: {len(padma_jaya_assign)} (MUST PRESERVE)")
        for a in padma_jaya_assign:
            print(f"    Assignment ID {a.get('id')}: student={a.get('student_id')}, instructor={a.get('instructor_id')}, assigned_by={a.get('assigned_by_id')}")

        # Jaya subjects & topics
        jaya_subjects = list(mdb.subjects.find({'instructor_id': 26}))
        print(f"  Jaya taught subjects: {len(jaya_subjects)} (MUST PRESERVE)")
        for s in jaya_subjects:
            print(f"    Subject ID {s.get('id')}: code={s.get('code')}, name='{s.get('name')}'")
            topics = list(mdb.topics.find({'subject_id': s.get('id')}))
            print(f"      Topics ({len(topics)}): {[t.get('name') for t in topics]}")

        # Padmavathi subjects (if any private student subjects)
        padma_subjects = list(mdb.subjects.find({'student_id': 8}))
        print(f"  Padmavathi private subjects: {len(padma_subjects)} (MUST PRESERVE)")

        # Jaya assessments
        jaya_assessments = list(mdb.assessments.find({'created_by': 26}))
        print(f"  Jaya assessments: {len(jaya_assessments)} (MUST PRESERVE)")

        # Padmavathi submissions
        padma_submissions = list(mdb.student_assessment_results.find({'student_id': 8}))
        print(f"  Padmavathi submissions: {len(padma_submissions)} (MUST PRESERVE)")

        # Padmavathi predictions & recommendations
        padma_predictions = list(mdb.prediction_records.find({'student_id': 8}))
        padma_recommendations = list(mdb.study_recommendations.find({'student_id': 8}))
        print(f"  Padmavathi predictions: {len(padma_predictions)} (MUST PRESERVE)")
        print(f"  Padmavathi recommendations: {len(padma_recommendations)} (MUST PRESERVE)")

        # Padmavathi & Jaya chat
        pj_cp = list(mdb.conversation_participants.find({'user_id': {'$in': [8, 26]}}))
        pj_conv_ids = list({cp.get('conversation_id') for cp in pj_cp})
        pj_messages = list(mdb.chat_messages.find({'conversation_id': {'$in': pj_conv_ids}}))
        print(f"  Padmavathi & Jaya conversations: {len(pj_conv_ids)} (MUST PRESERVE)")
        print(f"  Padmavathi & Jaya messages: {len(pj_messages)} (MUST PRESERVE)")

        # Notifications for Padmavathi & Jaya & Sai Nikhil
        kept_notifs = list(mdb.notifications.find({'user_id': {'$in': [8, 26, 35]}}))
        print(f"  Protected users notifications: {len(kept_notifs)} (MUST PRESERVE)")

        # Summary plan file
        plan_path = os.path.join(backup_dir, "cleanup_plan_summary.json")
        with open(plan_path, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': timestamp,
                'protected_accounts': [
                    {'id': 8, 'name': 'Padmavathi 2005', 'role': 'student', 'email': 's.v.padmavathi2005@gmail.com'},
                    {'id': 26, 'name': 'Jaya', 'role': 'instructor', 'email': 's.v.jayabharathi1979@gmail.com'},
                    {'id': 35, 'name': 'Sai Nikhil Kotha', 'role': 'admin', 'email': 'sainikhil.kotha44@gmail.com'}
                ],
                'accounts_to_delete_count': len(users_to_delete),
                'accounts_to_delete': [
                    {'id': u.get('id'), 'username': u.get('username'), 'email': u.get('email'), 'role': u.get('role')}
                    for u in sorted(users_to_delete, key=lambda x: x.get('id', 0))
                ],
                'dependent_records_to_delete': {
                    'student_instructor_assignments': len(del_assignments),
                    'subjects': len(del_subjects),
                    'topics': len(del_topics),
                    'topic_materials': len(del_materials),
                    'assessments': len(del_assessments),
                    'student_assessment_results': len(del_results),
                    'practice_quiz_attempts': len(del_pq_attempts),
                    'practice_quiz_sessions': len(del_pq_sessions),
                    'prediction_records': len(del_predictions),
                    'study_recommendations': len(del_recommendations),
                    'conversation_participants': len(del_cp),
                    'conversations': len(del_cp_conv_ids),
                    'chat_messages': len(del_messages),
                    'notifications': len(del_notifs),
                    'password_reset_otps': len(del_otps),
                    'instructor_alerts': len(del_alerts),
                    'alert_follow_ups': len(del_followups)
                }
            }, f, indent=2)
        print(f"\nPlan summary written to: {plan_path}")

if __name__ == '__main__':
    prepare_plan()

