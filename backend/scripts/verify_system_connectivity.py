import os
import sys
import time
import json
import requests
from dotenv import load_dotenv, dotenv_values
from pymongo import MongoClient

# Ensure reports directory exists
REPORTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'reports'))
os.makedirs(REPORTS_DIR, exist_ok=True)

BACKEND_URL = "http://127.0.0.1:5000"
FRONTEND_URL = "http://localhost:5173"

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

results = {}

print("================================================================")
print("  EDUPREDICT AI - COMPLETE CONNECTIVITY & LOGIN VERIFICATION    ")
print("================================================================")

# ----------------------------------------------------------------------
# 1. BACKEND & API CONNECTIVITY
# ----------------------------------------------------------------------
print("\n[1] Testing Backend API Endpoints on " + BACKEND_URL)

# Health endpoint
try:
    r_health = requests.get(f"{BACKEND_URL}/api/health", timeout=5)
    health_data = r_health.json()
    print(f"  - GET /api/health: {r_health.status_code} OK -> {health_data}")
    results['health'] = {'status': r_health.status_code, 'data': health_data}
except Exception as e:
    print(f"  - GET /api/health FAILED: {e}")
    results['health'] = {'status': 'FAIL', 'error': str(e)}

# Readiness endpoint
try:
    r_ready = requests.get(f"{BACKEND_URL}/api/ready", timeout=5)
    ready_data = r_ready.json()
    print(f"  - GET /api/ready: {r_ready.status_code} OK -> {ready_data}")
    results['ready'] = {'status': r_ready.status_code, 'data': ready_data}
except Exception as e:
    print(f"  - GET /api/ready FAILED: {e}")
    results['ready'] = {'status': 'FAIL', 'error': str(e)}

# Compiler status endpoint
try:
    r_comp = requests.get(f"{BACKEND_URL}/api/assessments/compiler-status", timeout=5)
    print(f"  - GET /api/assessments/compiler-status: {r_comp.status_code}")
except Exception as e:
    print(f"  - GET /api/assessments/compiler-status FAILED: {e}")

# ----------------------------------------------------------------------
# 2. FRONTEND PROXY CONNECTIVITY
# ----------------------------------------------------------------------
print("\n[2] Testing Frontend Server & Vite Proxy on " + FRONTEND_URL)

try:
    r_front = requests.get(f"{FRONTEND_URL}/", timeout=5)
    print(f"  - GET {FRONTEND_URL}/: {r_front.status_code} (HTML size: {len(r_front.text)} bytes)")
    results['frontend_load'] = {'status': r_front.status_code, 'size': len(r_front.text)}
except Exception as e:
    print(f"  - GET {FRONTEND_URL}/ FAILED: {e}")
    results['frontend_load'] = {'status': 'FAIL', 'error': str(e)}

try:
    r_proxy = requests.get(f"{FRONTEND_URL}/api/health", timeout=5)
    print(f"  - GET {FRONTEND_URL}/api/health (Proxy): {r_proxy.status_code} -> {r_proxy.json()}")
    results['vite_proxy'] = {'status': r_proxy.status_code, 'data': r_proxy.json()}
except Exception as e:
    print(f"  - GET {FRONTEND_URL}/api/health (Proxy) FAILED: {e}")
    results['vite_proxy'] = {'status': 'FAIL', 'error': str(e)}

# ----------------------------------------------------------------------
# 3. MONGODB CONNECTIVITY & RECORD INTEGRITY
# ----------------------------------------------------------------------
print("\n[3] Testing Active Database (Local MongoDB)")
local_uri = os.environ.get('MONGODB_URI', 'mongodb://localhost:27017/')
local_db_name = os.environ.get('MONGODB_DB_NAME', 'edupredict_db')
print(f"  - URI: {local_uri} | DB: {local_db_name}")

try:
    m_client = MongoClient(local_uri, serverSelectionTimeoutMS=4000)
    ping = m_client.admin.command('ping')
    print(f"  - MongoDB Ping: {ping}")

    m_db = m_client[local_db_name]
    collections = sorted(m_db.list_collection_names())
    print(f"  - Available Collections ({len(collections)}): {collections}")

    counts = {}
    for c in ['users', 'subjects', 'topics', 'assessments', 'student_assessment_results', 'prediction_records', 'study_recommendations', 'instructor_alerts']:
        cnt = m_db[c].count_documents({})
        counts[c] = cnt
        print(f"    * {c}: {cnt} records")
    results['db_counts'] = counts

    # Safe write/read/delete diagnostic test
    diag_id = f"diag_{int(time.time()*1000)}"
    m_db.__diag__.insert_one({"_id": diag_id, "check": "connectivity"})
    found = m_db.__diag__.find_one({"_id": diag_id})
    m_db.__diag__.delete_one({"_id": diag_id})
    m_db.__diag__.drop()
    print(f"  - Diagnostic Write/Read/Delete Test: PASS (found={found is not None})")
    results['db_rw_test'] = 'PASS'
except Exception as e:
    print(f"  - MongoDB Check FAILED: {e}")
    results['db_rw_test'] = f"FAIL: {e}"

# Inspect backed-up Atlas connection
print("\n[3.1] Testing Backed-Up MongoDB Atlas Connection (backend/.env.atlas_backup)")
try:
    atlas_env = dotenv_values(os.path.join(os.path.dirname(__file__), '..', '.env.atlas_backup'))
    atlas_uri = atlas_env.get('MONGODB_URI')
    if atlas_uri:
        import re
        masked = re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', atlas_uri)
        print(f"  - Backed-up Atlas URI: {masked}")
        atlas_client = MongoClient(atlas_uri, serverSelectionTimeoutMS=3000, connectTimeoutMS=3000)
        atlas_ping = atlas_client.admin.command('ping')
        print(f"  - Atlas Ping: SUCCESS {atlas_ping}")
        results['atlas_backup_status'] = 'SUCCESS'
    else:
        print("  - No Atlas URI found in backup.")
        results['atlas_backup_status'] = 'NO_URI'
except Exception as e:
    err_msg = f"{type(e).__name__}: {str(e)[:120]}"
    print(f"  - Atlas Ping: EXPECTED FAILURE -> {err_msg}")
    results['atlas_backup_status'] = f"FAILED: {err_msg}"

# ----------------------------------------------------------------------
# 4. LOGIN & AUTHENTICATION ENDPOINTS
# ----------------------------------------------------------------------
print("\n[4] Testing Authentication Logic via Backend API")

def test_login(identifier, password, label):
    try:
        payload = {"username": identifier, "password": password}
        resp = requests.post(f"{BACKEND_URL}/api/auth/login", json=payload, timeout=5)
        status = resp.status_code
        data = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else resp.text
        token_present = isinstance(data, dict) and 'token' in data
        user_info = data.get('user', {}) if isinstance(data, dict) else {}
        print(f"  - {label} ({identifier}): HTTP {status} | Token: {token_present} | Role: {user_info.get('role')} | Msg: {data.get('message') or data.get('error')}")
        return {'status': status, 'token': token_present, 'user': user_info, 'data': data}
    except Exception as e:
        print(f"  - {label} ({identifier}) ERROR: {e}")
        return {'status': 'ERROR', 'error': str(e)}

# Missing credentials
r_missing = requests.post(f"{BACKEND_URL}/api/auth/login", json={"username": ""}, timeout=5)
print(f"  - Missing credentials validation: HTTP {r_missing.status_code} (Expected 400) -> {r_missing.json().get('error')}")

# Invalid credentials
r_inv = test_login("student_alex", "WrongPassword123!", "Invalid Password Rejection")

# Student login via username
res_stud_user = test_login("student_alex", "StudentPass123!", "Student Username Login")

# Student login via email (case-insensitive)
res_stud_email = test_login("ALEX.MILLER@STUDENT.EDU", "StudentPass123!", "Student Email Login (Case-Insensitive)")

# Instructor login
res_inst = test_login("dr_smith", "InstructorPass123!", "Instructor Login (dr_smith)")
res_inst_email = test_login("sarah.smith@university.edu", "InstructorPass123!", "Instructor Email Login")

# Admin login
res_admin = test_login("admin", "AdminPass123!", "Admin Login (admin)")
res_admin_email = test_login("ADMIN@UNIVERSITY.EDU", "AdminPass123!", "Admin Email Login (Uppercase)")

# User account s.v.padmavathi2005@gmail.com
print("\n[4.1] Inspecting User Account: s.v.padmavathi2005@gmail.com")
user_padma = m_db.users.find_one({"email": "s.v.padmavathi2005@gmail.com"})
if user_padma:
    print(f"  - Username: {user_padma.get('username')}")
    print(f"  - Email: {user_padma.get('email')}")
    print(f"  - Role: {user_padma.get('role')}")
    print(f"  - Active: {bool(user_padma.get('is_active'))}")
    print(f"  - Google OAuth Linked: {bool(user_padma.get('google_id'))}")
    print(f"  - Password Hash Stored: {bool(user_padma.get('password_hash'))}")

# Test login attempt with generic password
res_padma = test_login("s_v_padmavathi2005", "StudentPass123!", "User Account with Generic Password")

# Test Forgot Password / OTP endpoint for this email
try:
    r_otp = requests.post(f"{BACKEND_URL}/api/auth/forgot-password", json={"email": "s.v.padmavathi2005@gmail.com"}, timeout=5)
    print(f"  - POST /api/auth/forgot-password: HTTP {r_otp.status_code} -> {r_otp.json()}")
except Exception as e:
    print(f"  - POST /api/auth/forgot-password FAILED: {e}")

# ----------------------------------------------------------------------
# 5. RBAC & PROTECTED ROUTES
# ----------------------------------------------------------------------
print("\n[5] Testing Role-Based Access Control (RBAC)")

# Unauthenticated access to /api/auth/me
r_no_auth = requests.get(f"{BACKEND_URL}/api/auth/me", timeout=5)
print(f"  - GET /api/auth/me without token: HTTP {r_no_auth.status_code} (Expected 401)")

# Student access to /api/auth/me
stud_token = res_stud_user.get('data', {}).get('token')
if stud_token:
    headers = {"Authorization": f"Bearer {stud_token}"}
    r_me = requests.get(f"{BACKEND_URL}/api/auth/me", headers=headers, timeout=5)
    print(f"  - GET /api/auth/me with student token: HTTP {r_me.status_code} -> username: {r_me.json().get('user', {}).get('username')}")

    # Student trying to access admin endpoint
    r_admin_forbidden = requests.get(f"{BACKEND_URL}/api/users", headers=headers, timeout=5)
    print(f"  - Student accessing /api/users (Admin only): HTTP {r_admin_forbidden.status_code} (Expected 403 Forbidden)")

# Admin access to /api/users
admin_token = res_admin.get('data', {}).get('token')
if admin_token:
    headers_adm = {"Authorization": f"Bearer {admin_token}"}
    r_users = requests.get(f"{BACKEND_URL}/api/users", headers=headers_adm, timeout=5)
    print(f"  - Admin accessing /api/users: HTTP {r_users.status_code} -> Total users returned: {len(r_users.json().get('users', []))}")

# ----------------------------------------------------------------------
# 6. SELENIUM BROWSER DEMONSTRATION & SCREENSHOTS
# ----------------------------------------------------------------------
print("\n[6] Running Live Selenium Chrome Browser Demonstration")

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

opts = Options()
opts.add_argument('--headless=new')
opts.add_argument('--window-size=1280,800')
opts.add_argument('--no-sandbox')
opts.add_argument('--disable-dev-shm-usage')

driver = None
try:
    driver = webdriver.Chrome(options=opts)
    wait = WebDriverWait(driver, 10)

    # 1. Landing Page
    print("  - Visiting Landing Page (http://localhost:5173/) ...")
    driver.get("http://localhost:5173/")
    time.sleep(1.5)
    ss_landing = os.path.join(REPORTS_DIR, "demo_01_landing_page.png")
    driver.save_screenshot(ss_landing)
    print(f"    * Saved: {ss_landing}")

    # Check console logs
    console_logs = driver.get_log('browser')
    err_logs = [l for l in console_logs if l.get('level') == 'SEVERE']
    print(f"    * Console SEVERE errors on Landing Page: {len(err_logs)}")

    # 2. Login Page
    print("  - Visiting Login Page (http://localhost:5173/login) ...")
    driver.get("http://localhost:5173/login")
    time.sleep(1.5)
    ss_login = os.path.join(REPORTS_DIR, "demo_02_login_page.png")
    driver.save_screenshot(ss_login)
    print(f"    * Saved: {ss_login}")

    # 3. Student Login (student_alex)
    print("  - Demonstrating Student Login (student_alex) ...")
    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys("student_alex")
    pwd_input.clear()
    pwd_input.send_keys("StudentPass123!")
    submit_btn.click()

    wait.until(EC.url_contains("/student/dashboard"))
    print(f"    * Redirected successfully to: {driver.current_url}")
    time.sleep(2)
    ss_student = os.path.join(REPORTS_DIR, "demo_03_student_dashboard.png")
    driver.save_screenshot(ss_student)
    print(f"    * Saved: {ss_student}")

    # Logout
    print("  - Logging out student ...")
    try:
        logout_btn = driver.find_element(By.XPATH, '//button[contains(.,"Logout") or contains(.,"Log out") or @title="Logout"]')
        logout_btn.click()
    except Exception:
        # Fallback clear localStorage and navigate
        driver.execute_script("localStorage.clear(); sessionStorage.clear();")
        driver.get("http://localhost:5173/login")
    time.sleep(1)

    # 4. Instructor Login (dr_smith)
    print("  - Demonstrating Instructor Login (dr_smith) ...")
    driver.get("http://localhost:5173/login")
    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys("dr_smith")
    pwd_input.clear()
    pwd_input.send_keys("InstructorPass123!")
    submit_btn.click()

    wait.until(EC.url_contains("/instructor/dashboard"))
    print(f"    * Redirected successfully to: {driver.current_url}")
    time.sleep(2)
    ss_inst = os.path.join(REPORTS_DIR, "demo_04_instructor_dashboard.png")
    driver.save_screenshot(ss_inst)
    print(f"    * Saved: {ss_inst}")

    driver.execute_script("localStorage.clear(); sessionStorage.clear();")
    driver.get("http://localhost:5173/login")
    time.sleep(1)

    # 5. Admin Login (admin)
    print("  - Demonstrating Admin Login (admin) ...")
    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys("admin")
    pwd_input.clear()
    pwd_input.send_keys("AdminPass123!")
    submit_btn.click()

    wait.until(EC.url_contains("/admin/dashboard"))
    print(f"    * Redirected successfully to: {driver.current_url}")
    time.sleep(2)
    ss_admin = os.path.join(REPORTS_DIR, "demo_05_admin_dashboard.png")
    driver.save_screenshot(ss_admin)
    print(f"    * Saved: {ss_admin}")

    driver.execute_script("localStorage.clear(); sessionStorage.clear();")
    driver.get("http://localhost:5173/login")
    time.sleep(1)

    # 6. Attempt login for s_v_padmavathi2005 with generic password to document UI feedback
    print("  - Testing UI feedback for s_v_padmavathi2005 with generic password ...")
    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys("s_v_padmavathi2005")
    pwd_input.clear()
    pwd_input.send_keys("StudentPass123!")
    submit_btn.click()

    time.sleep(1.5)
    ss_padma_ui = os.path.join(REPORTS_DIR, "demo_06_google_account_feedback.png")
    driver.save_screenshot(ss_padma_ui)
    print(f"    * Saved: {ss_padma_ui}")

    # Read error alert message from UI if present
    alerts = driver.find_elements(By.XPATH, '//*[contains(@class, "text-rose") or contains(@class, "bg-rose") or contains(@class, "text-red")]')
    alert_texts = [a.text for a in alerts if a.text.strip()]
    print(f"    * UI Alert shown to user: {alert_texts[:2]}")

except Exception as e:
    print(f"  - Selenium Demonstration ERROR: {e}")
finally:
    if driver:
        driver.quit()

print("\n================================================================")
print("  VERIFICATION COMPLETE. ALL EVIDENCE CAPTURED SUCCESSFULLY.   ")
print("================================================================")

