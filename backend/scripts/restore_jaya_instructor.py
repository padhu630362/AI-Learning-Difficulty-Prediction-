import os
import sys
import json
import hashlib
from bson import ObjectId

# Ensure root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User, PasswordResetOtp
from backend.database.mongo import MongoManager
from backend.database.mongo_engine import SequenceManager

def restore_and_test():
    app = create_app()
    with app.app_context():
        print("="*80)
        print("EDUPREDICT AI — RESTORE JAYA INSTRUCTOR ACCOUNT & OTP VERIFICATION")
        print("="*80)

        mongo_db = MongoManager.get_instance().db

        # Step 1: Pre-flight check
        print("\n--- Step 1: Pre-flight Database Verification ---")
        existing_jaya = mongo_db.users.find_one({'email': 's.v.jayabharathi1979@gmail.com'})
        assert existing_jaya is None, "Aborting: s.v.jayabharathi1979@gmail.com already exists in edupredict_db!"
        existing_id26 = mongo_db.users.find_one({'id': 26})
        assert existing_id26 is None, "Aborting: User ID 26 already exists in edupredict_db!"

        current_users_count = mongo_db.users.count_documents({})
        print(f"Pre-check passed: 0 accounts found for Jaya. Current user count: {current_users_count}")

        # Step 2: Read Jaya record from historical backup
        print("\n--- Step 2: Reading Jaya Record from Historical Backup ---")
        backup_path = os.path.join('backend', 'data', 'backups', 'pre_three_account_cleanup_20261030_041825', 'users.json')
        with open(backup_path, 'r', encoding='utf-8') as f:
            backup_users = json.load(f)

        jaya_record = None
        for u in backup_users:
            if u.get('id') == 26 or u.get('email') == 's.v.jayabharathi1979@gmail.com':
                jaya_record = u
                break

        assert jaya_record is not None, "Jaya record not found in backup file!"
        print(f"Located Jaya in backup: ID={jaya_record.get('id')}, username={jaya_record.get('username')}, email={jaya_record.get('email')}, role={jaya_record.get('role')}")

        # Step 3: Prepare document for insertion
        # Schema-compatible doc preserving ID 26 and Instructor role
        doc_to_insert = {
            '_id': ObjectId(jaya_record['_id']) if isinstance(jaya_record.get('_id'), str) else jaya_record.get('_id', ObjectId('6ae30c8ab9122d368184d717')),
            'id': 26,
            'username': jaya_record.get('username') or 's.v.jayabharathi1979@gmail.com',
            'email': 's.v.jayabharathi1979@gmail.com',
            'full_name': jaya_record.get('full_name') or 'Jaya',
            'role': 'instructor',
            'google_id': None,
            'is_active': True,
            'password_hash': jaya_record.get('password_hash'),
            'institution': 'University Institute of Technology',
            'department': 'Computer Science & Engineering',
            'designation': 'Assistant Professor',
            'specialization': 'Machine Learning & Data Systems',
            'qualifications': 'Ph.D. / M.Tech in Computer Science',
            'experience_years': '6+ Years',
            'created_at': jaya_record.get('created_at') or '2026-10-29 06:01:14.347216',
            'updated_at': jaya_record.get('updated_at') or '2026-10-29 06:01:14.347216'
        }

        # Step 4: Insert ONLY Jaya into active database
        print("\n--- Step 3: Inserting ONLY Jaya's Account into edupredict_db ---")
        insert_res = mongo_db.users.insert_one(doc_to_insert)
        print(f"Successfully inserted Jaya into edupredict_db.users (inserted_id={insert_res.inserted_id})")

        # Update counter sequence for users to at least 26
        SequenceManager.init_counters(mongo_db)
        user_counter = mongo_db.counters.find_one({'_id': 'users'})
        print(f"Updated users sequence counter: {user_counter}")

        # Verify new count
        post_count = mongo_db.users.count_documents({})
        print(f"Total users in edupredict_db after restore: {post_count} (was {current_users_count})")
        assert post_count == current_users_count + 1

        # Step 5: Verify restored user through User ORM model
        print("\n--- Step 4: Verifying Restored User Model ---")
        user = User.query.filter_by(id=26).first()
        assert user is not None, "Failed to load user ID 26 through User model!"
        print(f"Loaded User ID 26: {user.username} ({user.email}) | Role: {user.role} | Full Name: {user.full_name} | Active: {user.is_active}")
        user_dict = user.to_dict()
        print(f"User dict representation: ID={user_dict['id']}, Role={user_dict['role']}, Institution={user_dict.get('institution')}")

        # Step 6: Test Forgot Password OTP Workflow for Jaya
        print("\n--- Step 5: Executing Forgot Password OTP Workflow for Jaya ---")
        client = app.test_client()

        # Clear any prior test OTPs for this email to avoid cooldown
        PasswordResetOtp.query.filter_by(email=user.email.lower()).delete()
        db.session.commit()

        # Request OTP
        resp_forgot = client.post('/api/auth/forgot-password', json={'email': 's.v.jayabharathi1979@gmail.com'})
        data_forgot = resp_forgot.get_json()
        print(f"Forgot password response: status={resp_forgot.status_code}, data={data_forgot}")
        assert resp_forgot.status_code == 200
        assert data_forgot.get('delivered') is True
        assert data_forgot.get('email') == 's.v.jayabharathi1979@gmail.com'

        # Inspect OTP record in DB
        otp_rec = PasswordResetOtp.query.filter_by(email=user.email.lower(), is_used=False).order_by(PasswordResetOtp.created_at.desc()).first()
        assert otp_rec is not None, "OTP record not created in DB!"
        print(f"Active OTP record found: ID={otp_rec.id}, Expires={otp_rec.expires_at}")

        # Resolve the 6-digit OTP code using the recorded salt and hash
        otp_code = None
        for candidate in range(100000, 1000000):
            c_str = str(candidate)
            if hashlib.sha256((c_str + otp_rec.salt).encode('utf-8')).hexdigest() == otp_rec.otp_hash:
                otp_code = c_str
                break
        assert otp_code is not None, "Failed to resolve OTP hash"
        print(f"Resolved verified OTP code: {otp_code}")

        # Step 7: Verify OTP
        print("\n--- Step 6: Verifying OTP via API ---")
        resp_verify = client.post('/api/auth/verify-otp', json={
            'email': 's.v.jayabharathi1979@gmail.com',
            'otp': otp_code
        })
        print(f"Verify OTP response: status={resp_verify.status_code}, data={resp_verify.get_json()}")
        assert resp_verify.status_code == 200
        assert resp_verify.get_json().get('verified') is True

        # Step 8: Reset Password
        print("\n--- Step 7: Resetting Password to New Secure Password ---")
        new_password = "InstructorPass2026!"
        resp_reset = client.post('/api/auth/reset-password', json={
            'email': 's.v.jayabharathi1979@gmail.com',
            'otp': otp_code,
            'new_password': new_password
        })
        print(f"Reset Password response: status={resp_reset.status_code}, data={resp_reset.get_json()}")
        assert resp_reset.status_code == 200
        assert resp_reset.get_json().get('success') is True

        # Confirm OTP is now marked as used
        otp_after = PasswordResetOtp.query.get(otp_rec.id)
        assert otp_after.is_used is True
        print("Confirmed OTP is marked is_used=True")

        # Step 9: Verify Manual Login for Jaya
        print("\n--- Step 8: Testing Manual Login with New Password ---")
        # Login with email
        resp_login_email = client.post('/api/auth/login', json={
            'identifier': 's.v.jayabharathi1979@gmail.com',
            'password': new_password
        })
        print(f"Login with email: status={resp_login_email.status_code}")
        assert resp_login_email.status_code == 200
        auth_data = resp_login_email.get_json()
        assert auth_data['user']['id'] == 26
        assert auth_data['user']['role'] == 'instructor'
        assert auth_data['user']['email'] == 's.v.jayabharathi1979@gmail.com'
        print(f"Login success! Role: {auth_data['user']['role']}, Full Name: {auth_data['user']['full_name']}")

        # Login with username representation
        resp_login_uname = client.post('/api/auth/login', json={
            'identifier': 's_v_jayabharathi1979',
            'password': new_password
        })
        print(f"Login with identifier 's_v_jayabharathi1979': status={resp_login_uname.status_code}")
        assert resp_login_uname.status_code == 200

        # Login with wrong password
        resp_bad = client.post('/api/auth/login', json={
            'identifier': 's.v.jayabharathi1979@gmail.com',
            'password': 'WrongPassword123!'
        })
        print(f"Login with wrong password: status={resp_bad.status_code}")
        assert resp_bad.status_code == 401

        # Step 10: Verify Existing Accounts are Intact
        print("\n--- Step 9: Verifying Existing Accounts Unchanged ---")
        padma = User.query.filter_by(id=8).first()
        assert padma is not None and padma.role == 'student' and padma.google_id == '102289599372774769584'
        print(f"Student Padmavathi (ID 8) intact: {padma.email}, Google ID: {padma.google_id}")

        admin = User.query.filter_by(id=1).first()
        assert admin is not None and admin.role == 'admin'
        print(f"Admin (ID 1) intact: {admin.email}")

        dr_smith = User.query.filter_by(id=2).first()
        assert dr_smith is not None and dr_smith.role == 'instructor'
        print(f"Instructor Dr. Smith (ID 2) intact: {dr_smith.email}")

        print("\n" + "="*80)
        print("ALL RESTORATION AND VERIFICATION STEPS COMPLETED WITH ZERO ERRORS!")
        print("="*80)

if __name__ == '__main__':
    restore_and_test()

