import os
import json
from datetime import datetime
from backend.app import create_app

app = create_app()

def audit_and_backup_test_accounts():
    with app.app_context():
        from backend.database.mongo import MongoManager
        db = MongoManager.get_instance().db
        from backend.models.user import User

        test_patterns = [
            'verify_student_',
            'verify_inst_',
            'otp_user_',
            'route_student_',
            'atlas_student_test',
            'attacker_admin'
        ]

        all_users = User.query.all()
        test_accounts = []
        real_accounts = []

        for u in all_users:
            uname = (u.username or '').lower()
            email = (u.email or '').lower()
            is_test = any(p in uname or p in email for p in test_patterns)
            if is_test:
                test_accounts.append(u)
            else:
                real_accounts.append(u)

        print(f"Total Users: {len(all_users)}")
        print(f"Real Accounts: {len(real_accounts)}")
        print(f"Automated Test Accounts: {len(test_accounts)}")

        backup_data = {
            'created_at': datetime.utcnow().isoformat(),
            'total_test_accounts': len(test_accounts),
            'accounts': []
        }

        for t in test_accounts:
            # Check dependencies
            assessments = list(db.student_assessment_results.find({'student_id': t.id}))
            assignments = list(db.student_instructor_assignments.find({
                '$or': [{'student_id': t.id}, {'instructor_id': t.id}]
            }))
            predictions = list(db.prediction_records.find({'student_id': t.id}))
            
            account_data = {
                'user': t.to_dict(),
                'dependencies': {
                    'assessment_results_count': len(assessments),
                    'assignments_count': len(assignments),
                    'predictions_count': len(predictions)
                }
            }
            backup_data['accounts'].append(account_data)

        backup_dir = os.path.join('backend', 'data', 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        backup_path = os.path.join(backup_dir, 'automated_test_accounts_backup.json')

        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2)

        print(f"\nSuccessfully created test accounts backup at: {backup_path}")
        print("\n=== IDENTIFIED TEST ACCOUNTS SUMMARY ===")
        for a in backup_data['accounts']:
            u = a['user']
            dep = a['dependencies']
            print(f"ID: {u['id']:2d} | Username: {u['username']:25s} | Role: {u['role']:10s} | Results: {dep['assessment_results_count']} | Assignments: {dep['assignments_count']}")

if __name__ == '__main__':
    audit_and_backup_test_accounts()

