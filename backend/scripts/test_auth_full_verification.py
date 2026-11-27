import os
import sys
import hashlib
from datetime import datetime, timedelta

# Ensure root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User, PasswordResetOtp
from backend.routes.auth import find_user_by_identifier

def run_tests():
    app = create_app()
    with app.app_context():
        print("="*70)
        print("EDUPREDICT AI — AUTHENTICATION & OTP RECOVERY VERIFICATION SUITE")
        print("="*70)

        # 1. Check user record exists
        user = User.query.filter_by(id=8).first()
        assert user is not None, "User 8 not found"
        print(f"[PASS] User 8 found: {user.username} ({user.email}), role: {user.role}, google_id: {user.google_id}")

        # 2. Check identifier matching across all representations
        test_identifiers = [
            's_v_padmavathi2005',
            'S_V_PADMAVATHI2005',
            's.v.padmavathi2005',
            'S.V.PADMAVATHI2005',
            's.v.padmavathi2005@gmail.com',
            'S.V.PADMAVATHI2005@GMAIL.COM',
            's_v_padmavathi2005@gmail.com',
            'S_V_PADMAVATHI2005@GMAIL.COM'
        ]
        client = app.test_client()

        for ident in test_identifiers:
            u = find_user_by_identifier(ident)
            assert u is not None and u.id == 8, f"Failed matching identifier: {ident}"
            print(f"  [PASS] Identifier matched User 8: '{ident}'")

        # 3. Test Forgot Password endpoint with username
        print("\n--- Testing Forgot Password via API ---")
        # Ensure rate limit / cooldown doesn't block by cleaning old OTPs
        PasswordResetOtp.query.filter_by(email=user.email.lower()).delete()
        db.session.commit()

        resp = client.post('/api/auth/forgot-password', json={'identifier': 's_v_padmavathi2005'})
        print(f"Forgot password response: status={resp.status_code}, data={resp.get_json()}")
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
        data = resp.get_json()
        assert data.get('email') == 's.v.padmavathi2005@gmail.com'

        # Find the newly created OTP in DB
        otp_rec = PasswordResetOtp.query.filter_by(email=user.email.lower(), is_used=False).order_by(PasswordResetOtp.created_at.desc()).first()
        assert otp_rec is not None, "OTP record not created in DB"
        print(f"  [PASS] OTP record created in DB. Salt: {otp_rec.salt[:8]}..., Hash: {otp_rec.otp_hash[:16]}...")

        # We know the salt, let's brute-force the 6-digit code locally in microseconds to verify it
        found_code = None
        for code_int in range(100000, 1000000):
            c_str = str(code_int)
            h = hashlib.sha256((c_str + otp_rec.salt).encode('utf-8')).hexdigest()
            if h == otp_rec.otp_hash:
                found_code = c_str
                break
        assert found_code is not None, "Failed to resolve OTP hash"
        print(f"  [PASS] Cryptographic verification confirmed: 6-digit OTP hash matches salt")

        # 4. Test Verify OTP using USERNAME instead of email
        print("\n--- Testing Verify OTP using username ---")
        resp_verify = client.post('/api/auth/verify-otp', json={'email': 's_v_padmavathi2005', 'otp': found_code})
        print(f"Verify OTP (username) response: status={resp_verify.status_code}, data={resp_verify.get_json()}")
        assert resp_verify.status_code == 200, f"Expected 200, got {resp_verify.status_code}"
        assert resp_verify.get_json().get('verified') is True

        # Test invalid OTP code rejection
        resp_bad = client.post('/api/auth/verify-otp', json={'email': 's_v_padmavathi2005', 'otp': '999999'})
        assert resp_bad.status_code == 400
        print(f"  [PASS] Invalid OTP correctly rejected (status 400)")

        # 5. Test Reset Password using username
        print("\n--- Testing Reset Password using username ---")
        test_new_pwd = "StudentSecure2026!"
        resp_reset = client.post('/api/auth/reset-password', json={
            'email': 's_v_padmavathi2005',
            'otp': found_code,
            'new_password': test_new_pwd
        })
        print(f"Reset Password response: status={resp_reset.status_code}, data={resp_reset.get_json()}")
        assert resp_reset.status_code == 200, f"Expected 200, got {resp_reset.status_code}"

        # 6. Verify User can now log in manually with both username and email!
        print("\n--- Testing Manual Login with configured password ---")
        # Login with username
        resp_login_uname = client.post('/api/auth/login', json={
            'identifier': 's_v_padmavathi2005',
            'password': test_new_pwd
        })
        print(f"Login with username response: status={resp_login_uname.status_code}")
        assert resp_login_uname.status_code == 200, f"Expected 200, got {resp_login_uname.status_code}"
        token1 = resp_login_uname.get_json().get('token')
        assert token1 is not None

        # Login with email
        resp_login_email = client.post('/api/auth/login', json={
            'identifier': 's.v.padmavathi2005@gmail.com',
            'password': test_new_pwd
        })
        print(f"Login with email response: status={resp_login_email.status_code}")
        assert resp_login_email.status_code == 200, f"Expected 200, got {resp_login_email.status_code}"

        # Login with case-insensitive username
        resp_login_caps = client.post('/api/auth/login', json={
            'identifier': 'S_V_PADMAVATHI2005',
            'password': test_new_pwd
        })
        assert resp_login_caps.status_code == 200
        print(f"  [PASS] Login with UPPERCASE username succeeded (status 200)")

        # Wrong password rejection
        resp_login_wrong = client.post('/api/auth/login', json={
            'identifier': 's_v_padmavathi2005',
            'password': 'WrongPassword123!'
        })
        assert resp_login_wrong.status_code == 401
        print(f"  [PASS] Wrong password correctly rejected with 401: {resp_login_wrong.get_json()}")

        # 7. Check that Google OAuth link is completely preserved
        user_after = User.query.filter_by(id=8).first()
        assert user_after.google_id == '102289599372774769584'
        assert user_after.email == 's.v.padmavathi2005@gmail.com'
        assert user_after.role == 'student'
        print(f"\n[PASS] Google account link preserved intact: google_id={user_after.google_id}")

        print("\nALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")

if __name__ == '__main__':
    run_tests()
