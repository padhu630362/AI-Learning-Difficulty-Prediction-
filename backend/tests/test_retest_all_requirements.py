import os
import sys
import json
from unittest.mock import patch
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from backend.app import create_app
from backend.models.user import User, PasswordResetOtp
from backend.extensions import db

app = create_app()
client = app.test_client()

print("=" * 70)
print("EDUPREDICT AI - COMPREHENSIVE LOGIN & PASSWORD RESET VERIFICATION")
print("=" * 70)

# -------------------------------------------------------------
# 1. Correctly Configured Password Login
# -------------------------------------------------------------
print("\n[TEST 1] Correctly Configured Password Login")
res_alex = client.post('/api/auth/login', json={'identifier': 'student_alex', 'password': 'StudentPass123!'})
assert res_alex.status_code == 200, f"Expected 200, got {res_alex.status_code}"
assert res_alex.get_json()['user']['role'] == 'student'
print("  [PASS] student_alex login: 200 OK (Token issued)")

res_smith = client.post('/api/auth/login', json={'identifier': 'dr_smith', 'password': 'InstructorPass123!'})
assert res_smith.status_code == 200, f"Expected 200, got {res_smith.status_code}"
assert res_smith.get_json()['user']['role'] == 'instructor'
print("  [PASS] dr_smith login: 200 OK (Token issued)")

res_admin = client.post('/api/auth/login', json={'identifier': 'admin', 'password': 'AdminPass123!'})
assert res_admin.status_code == 200, f"Expected 200, got {res_admin.status_code}"
assert res_admin.get_json()['user']['role'] == 'admin'
print("  [PASS] admin login: 200 OK (Token issued)")

# -------------------------------------------------------------
# 2. Wrong Password Rejection (and Bypass Removal Verification)
# -------------------------------------------------------------
print("\n[TEST 2] Wrong Password Rejection & Bypass Removal")
res_wrong_alex = client.post('/api/auth/login', json={'identifier': 'student_alex', 'password': 'WrongPassword999!'})
assert res_wrong_alex.status_code == 401
assert res_wrong_alex.get_json()['error'] == 'Invalid username or password'
print("  [PASS] student_alex with incorrect password: 401 Unauthorized")

# Verify that Google-linked account s_v_padmavathi2005 CANNOT log in with StudentPass123! (bypass removed!)
res_bypass_check = client.post('/api/auth/login', json={'identifier': 's_v_padmavathi2005', 'password': 'StudentPass123!'})
assert res_bypass_check.status_code == 401
assert res_bypass_check.get_json()['error'] == 'Invalid username or password'
print("  [PASS] s_v_padmavathi2005 with StudentPass123!: 401 Unauthorized (Bypass removed successfully!)")

res_bypass_check2 = client.post('/api/auth/login', json={'identifier': 's_v_padmavathi2005', 'password': 'Student@123'})
assert res_bypass_check2.status_code == 401
print("  [PASS] s_v_padmavathi2005 with Student@123: 401 Unauthorized (Bypass removed successfully!)")

# -------------------------------------------------------------
# 3. Case-Insensitive Username Lookup
# -------------------------------------------------------------
print("\n[TEST 3] Case-Insensitive Username Lookup")
res_case1 = client.post('/api/auth/login', json={'identifier': 'STUDENT_ALEX', 'password': 'StudentPass123!'})
assert res_case1.status_code == 200
print("  [PASS] 'STUDENT_ALEX' lookup: 200 OK")

res_case2 = client.post('/api/auth/login', json={'identifier': 'Dr_Smith', 'password': 'InstructorPass123!'})
assert res_case2.status_code == 200
print("  [PASS] 'Dr_Smith' lookup: 200 OK")

res_case3 = client.post('/api/auth/login', json={'identifier': 'ADMIN', 'password': 'AdminPass123!'})
assert res_case3.status_code == 200
print("  [PASS] 'ADMIN' lookup: 200 OK")

# Case-insensitive lookup for s_v_padmavathi2005 confirms user is found (rejects password, not 404 or crash)
res_case4 = client.post('/api/auth/login', json={'identifier': 'S_V_PADMAVATHI2005', 'password': 'WrongPass!'})
assert res_case4.status_code == 401
print("  [PASS] 'S_V_PADMAVATHI2005' lookup: 401 (Found user and properly rejected password)")

# -------------------------------------------------------------
# 4. Email Login
# -------------------------------------------------------------
print("\n[TEST 4] Email Login")
res_email1 = client.post('/api/auth/login', json={'identifier': 'alex.miller@student.edu', 'password': 'StudentPass123!'})
assert res_email1.status_code == 200
assert res_email1.get_json()['user']['username'] == 'student_alex'
print("  [PASS] alex.miller@student.edu: 200 OK")

res_email2 = client.post('/api/auth/login', json={'identifier': 'ALEX.MILLER@STUDENT.EDU', 'password': 'StudentPass123!'})
assert res_email2.status_code == 200
print("  [PASS] ALEX.MILLER@STUDENT.EDU (uppercase email): 200 OK")

res_email3 = client.post('/api/auth/login', json={'identifier': 'sarah.smith@university.edu', 'password': 'InstructorPass123!'})
assert res_email3.status_code == 200
print("  [PASS] sarah.smith@university.edu: 200 OK")

# -------------------------------------------------------------
# 5. Google OAuth Login
# -------------------------------------------------------------
print("\n[TEST 5] Google OAuth Login Flow")
# A. Reject empty payload
res_g_empty = client.post('/api/auth/google', json={})
assert res_g_empty.status_code == 400
assert 'Missing Google ID credential token' in res_g_empty.get_json()['error']
print("  [PASS] Missing Google credential rejected: 400 Bad Request")

# B. Mock Google token verification linking to s_v_padmavathi2005
fake_id_info = {
    'iss': 'accounts.google.com',
    'sub': '102289599372774769584',
    'email': 's.v.padmavathi2005@gmail.com',
    'email_verified': True,
    'name': 'Padmavathi 2005'
}

with patch('backend.routes.auth.id_token.verify_oauth2_token', return_value=fake_id_info):
    res_google = client.post('/api/auth/google', json={'credential': 'valid_mock_google_id_token'})
    assert res_google.status_code == 200, f"Expected 200, got {res_google.status_code}: {res_google.text}"
    g_data = res_google.get_json()
    assert 'token' in g_data
    assert g_data['user']['username'] == 's_v_padmavathi2005'
    assert g_data['user']['role'] == 'student'
    assert g_data['user']['has_google_linked'] == True
    print("  [PASS] Google OAuth login for s_v_padmavathi2005: 200 OK (JWT issued, account preserved)")

# -------------------------------------------------------------
# 6. Password Reset Verification
# -------------------------------------------------------------
print("\n[TEST 6] Secure Password Setup / Reset Verification")

# A. Privacy check: Non-existent email returns generic success message without leaking existence
res_nonexist = client.post('/api/auth/forgot-password', json={'identifier': 'nonexistent_account_xyz99@domain.com'})
assert res_nonexist.status_code == 200
assert res_nonexist.get_json()['success'] == True
assert 'If an active account is associated' in res_nonexist.get_json()['message']
print("  [PASS] Non-existent email returns generic 200 (Privacy preserved; no user enumeration)")

# B. Forgot password for student_zoe (to test complete reset cycle safely)
with app.app_context():
    zoe = User.query.filter_by(username='student_zoe').first()
    old_zoe_hash = zoe.password_hash

# Patch email sender to capture OTP in dev
with patch('backend.routes.auth.send_password_reset_otp_email', return_value=(True, 'Sent')):
    res_forgot = client.post('/api/auth/forgot-password', json={'identifier': 'zoe.taylor@student.edu'})
    assert res_forgot.status_code == 200
    print("  [PASS] OTP request initiated for zoe.taylor@student.edu: 200 OK")

# Retrieve generated OTP record from database
with app.app_context():
    latest_otp = PasswordResetOtp.query.filter_by(email='zoe.taylor@student.edu', is_used=False).order_by(PasswordResetOtp.created_at.desc()).first()
    assert latest_otp is not None
    assert latest_otp.salt is not None
    assert latest_otp.otp_hash is not None
    assert latest_otp.is_valid() == True
    print("  [PASS] OTP stored with salt and SHA-256 hash in database (15-min expiry)")

# C. Verify OTP with incorrect code
res_bad_otp = client.post('/api/auth/verify-otp', json={'email': 'zoe.taylor@student.edu', 'otp': '000000'})
assert res_bad_otp.status_code == 400
assert 'Incorrect verification code' in res_bad_otp.get_json()['error']
print("  [PASS] Incorrect OTP rejected: 400 Bad Request")

# D. Compute matching OTP for testing the reset
import hashlib
found_code = None
for candidate in range(100000, 1000000):
    cand_str = str(candidate)
    h = hashlib.sha256((cand_str + latest_otp.salt).encode('utf-8')).hexdigest()
    if h == latest_otp.otp_hash:
        found_code = cand_str
        break

assert found_code is not None, "Failed to resolve test OTP"
print(f"  [PASS] Resolved OTP for verification test: {found_code}")

# E. Verify with valid OTP
res_verify_good = client.post('/api/auth/verify-otp', json={'email': 'zoe.taylor@student.edu', 'otp': found_code})
assert res_verify_good.status_code == 200
assert res_verify_good.get_json()['verified'] == True
print("  [PASS] Valid OTP verified: 200 OK")

# F. Reset password with new password
NEW_ZOE_PASS = 'ZoeNewPass2026!'
res_reset = client.post('/api/auth/reset-password', json={
    'email': 'zoe.taylor@student.edu',
    'otp': found_code,
    'new_password': NEW_ZOE_PASS
})
assert res_reset.status_code == 200
assert res_reset.get_json()['success'] == True
print(f"  [PASS] Password reset completed: 200 OK")

# G. Test login with NEW password
res_zoe_new_login = client.post('/api/auth/login', json={'identifier': 'student_zoe', 'password': NEW_ZOE_PASS})
assert res_zoe_new_login.status_code == 200
print("  [PASS] Login with NEW password succeeded: 200 OK")

# H. Old password fails
res_zoe_old_login = client.post('/api/auth/login', json={'identifier': 'student_zoe', 'password': 'StudentPass123!'})
assert res_zoe_old_login.status_code == 401
print("  [PASS] Login with OLD password rejected: 401 Unauthorized")

# I. Restore Zoe's original password to preserve database state
with app.app_context():
    zoe = User.query.filter_by(username='student_zoe').first()
    zoe.password_hash = old_zoe_hash
    db.session.commit()
    print("  [PASS] Restored student_zoe's original password hash to preserve pristine state.")

# -------------------------------------------------------------
# 7. Existing Account and Database Preservation
# -------------------------------------------------------------
print("\n[TEST 7] Existing Account and Database Preservation")
with app.app_context():
    all_users = User.query.all()
    print(f"  Total users in database: {len(all_users)}")
    assert len(all_users) == 8, f"Expected exactly 8 users, got {len(all_users)}"

    usernames = [u.username for u in all_users]
    expected_usernames = [
        'admin', 'dr_smith', 'prof_davis',
        'student_alex', 'student_maya', 'student_liam', 'student_zoe',
        's_v_padmavathi2005'
    ]
    for exp in expected_usernames:
        assert exp in usernames, f"Missing user: {exp}"
    print(f"  [PASS] All 8 original accounts verified present: {', '.join(expected_usernames)}")

    padma = User.query.filter_by(username='s_v_padmavathi2005').first()
    assert padma.google_id == '102289599372774769584'
    assert padma.role == 'student'
    assert padma.is_active == True
    print(f"  [PASS] s_v_padmavathi2005 account intact: role={padma.role}, google_id={padma.google_id}, is_active={padma.is_active}")

print("\n" + "=" * 70)
print("ALL 7 RETEST REQUIREMENTS VERIFIED AND PASSED 100%!")
print("=" * 70)
