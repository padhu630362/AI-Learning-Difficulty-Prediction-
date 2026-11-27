"""
EduPredict AI — End-to-End Multi-Tab Session Isolation Verification
Tests concurrent Student, Instructor, and Admin dashboards running in THREE TABS of the SAME browser instance.
Validates:
1. Strict sessionStorage isolation across tabs on the same origin.
2. Independent session state and concurrent rendering without cross-tab overwriting.
3. Tab-scoped Bearer token propagation in API requests.
4. Server-side role enforcement (RBAC) rejecting unauthorized role escalations.
5. Independent tab refreshes preserving respective roles.
6. Independent tab logouts that do not affect other authenticated tabs.
"""

import os
import sys
import time
import json
import jwt
from datetime import datetime, timedelta

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from backend.app import create_app
from backend.database.mongo import MongoManager

BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:5000/api"

def get_chrome_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--disable-notifications")
    options.add_argument("--log-level=3")

    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    for p in chrome_paths:
        if os.path.exists(p):
            options.binary_location = p
            break

    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(10)
    return driver

def make_token(user_id, role, username, secret_key):
    payload = {
        'sub': str(user_id),
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, secret_key, algorithm='HS256')

def run_multitab_session_test():
    app = create_app()
    with app.app_context():
        mdb = MongoManager.get_instance().db
        secret_key = app.config['JWT_SECRET_KEY']

        print("\n" + "="*80, flush=True)
        print("EDUPREDICT AI — THREE-TAB SESSION ISOLATION E2E VERIFICATION", flush=True)
        print("="*80, flush=True)
        print(f"Timestamp: {datetime.utcnow().isoformat()} UTC", flush=True)

        # 1. Fetch the 3 protected canonical accounts
        student_doc = mdb.users.find_one({'id': 8})
        instructor_doc = mdb.users.find_one({'id': 26})
        admin_doc = mdb.users.find_one({'id': 35})

        assert student_doc, "Student account ID 8 not found in Atlas!"
        assert instructor_doc, "Instructor account ID 26 not found in Atlas!"
        assert admin_doc, "Admin account ID 35 not found in Atlas!"

        print(f"[Users Loaded]", flush=True)
        print(f"  Student (ID 8):    {student_doc.get('full_name')} ({student_doc.get('username')})", flush=True)
        print(f"  Instructor (ID 26): {instructor_doc.get('full_name')} ({instructor_doc.get('username')})", flush=True)
        print(f"  Admin (ID 35):      {admin_doc.get('full_name')} ({admin_doc.get('username')})", flush=True)

        # Generate tokens
        student_token = make_token(8, 'student', student_doc.get('username'), secret_key)
        instructor_token = make_token(26, 'instructor', instructor_doc.get('username'), secret_key)
        admin_token = make_token(35, 'admin', admin_doc.get('username'), secret_key)

        student_user = {
            'id': student_doc['id'],
            'username': student_doc['username'],
            'email': student_doc['email'],
            'full_name': student_doc.get('full_name', ''),
            'role': student_doc['role'],
            'is_active': student_doc.get('is_active', True)
        }
        instructor_user = {
            'id': instructor_doc['id'],
            'username': instructor_doc['username'],
            'email': instructor_doc['email'],
            'full_name': instructor_doc.get('full_name', ''),
            'role': instructor_doc['role'],
            'is_active': instructor_doc.get('is_active', True)
        }
        admin_user = {
            'id': admin_doc['id'],
            'username': admin_doc['username'],
            'email': admin_doc['email'],
            'full_name': admin_doc.get('full_name', ''),
            'role': admin_doc['role'],
            'is_active': admin_doc.get('is_active', True)
        }

    results = {}

    driver = get_chrome_driver()
    try:
        # =====================================================================
        # PHASE 1: TAB 1 — Student Login & Dashboard
        # =====================================================================
        print("\n--- Phase 1: Initialize Tab 1 as Student ---", flush=True)
        driver.get(f"{BASE_URL}/login")
        time.sleep(2)
        tab_student = driver.current_window_handle

        # Inject student session into sessionStorage (isolated to Tab 1)
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, student_token, json.dumps(student_user))

        driver.get(f"{BASE_URL}/student/dashboard")
        time.sleep(2.5)

        student_url = driver.current_url
        print(f"  Tab 1 URL: {student_url}", flush=True)
        assert "/student/dashboard" in student_url, f"Expected /student/dashboard, got {student_url}"
        
        # Verify student page content
        body_text_tab1 = driver.find_element(By.TAG_NAME, "body").text
        assert "Padmavathi" in body_text_tab1 or "Student" in body_text_tab1, "Student portal indicator missing in Tab 1"
        print("  [PASSED] Tab 1 loaded Student Dashboard successfully.", flush=True)
        results['tab_1_student_dashboard'] = "PASSED"

        # =====================================================================
        # PHASE 2: TAB 2 — Open Tab 2 & Verify Clean Storage, then Instructor Login
        # =====================================================================
        print("\n--- Phase 2: Initialize Tab 2 as Instructor ---", flush=True)
        driver.switch_to.new_window('tab')
        driver.get(f"{BASE_URL}/login")
        time.sleep(1.5)

        tab_instructor = driver.current_window_handle
        assert tab_instructor != tab_student, "Tab 2 handle matches Tab 1!"

        # CRITICAL TEST: Verify Tab 2 does NOT inherit Tab 1's sessionStorage
        tab2_initial_token = driver.execute_script("return sessionStorage.getItem('token');")
        tab2_initial_user = driver.execute_script("return sessionStorage.getItem('user');")
        print(f"  Tab 2 Initial Token: {tab2_initial_token}", flush=True)
        print(f"  Tab 2 Initial User:  {tab2_initial_user}", flush=True)
        assert tab2_initial_token is None, "FAILURE: Tab 2 leaked Tab 1's token!"
        assert tab2_initial_user is None, "FAILURE: Tab 2 leaked Tab 1's user profile!"
        print("  [PASSED] Tab 2 has isolated empty sessionStorage (no leak from Tab 1).", flush=True)
        results['tab_2_storage_isolation'] = "PASSED"

        # Now inject Instructor session into Tab 2
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, instructor_token, json.dumps(instructor_user))

        driver.get(f"{BASE_URL}/instructor/dashboard")
        time.sleep(2.5)

        instructor_url = driver.current_url
        print(f"  Tab 2 URL: {instructor_url}", flush=True)
        assert "/instructor/dashboard" in instructor_url, f"Expected /instructor/dashboard, got {instructor_url}"
        
        body_text_tab2 = driver.find_element(By.TAG_NAME, "body").text
        assert "Instructor" in body_text_tab2 or "Jaya" in body_text_tab2, "Instructor portal indicator missing in Tab 2"
        print("  [PASSED] Tab 2 loaded Instructor Dashboard successfully.", flush=True)
        results['tab_2_instructor_dashboard'] = "PASSED"

        # =====================================================================
        # PHASE 3: TAB 3 — Open Tab 3 & Verify Clean Storage, then Admin Login
        # =====================================================================
        print("\n--- Phase 3: Initialize Tab 3 as Admin ---", flush=True)
        driver.switch_to.new_window('tab')
        driver.get(f"{BASE_URL}/login")
        time.sleep(1.5)

        tab_admin = driver.current_window_handle
        assert tab_admin not in (tab_student, tab_instructor), "Tab 3 handle collided!"

        # CRITICAL TEST: Verify Tab 3 does NOT inherit Tab 1 or Tab 2's sessionStorage
        tab3_initial_token = driver.execute_script("return sessionStorage.getItem('token');")
        tab3_initial_user = driver.execute_script("return sessionStorage.getItem('user');")
        print(f"  Tab 3 Initial Token: {tab3_initial_token}", flush=True)
        print(f"  Tab 3 Initial User:  {tab3_initial_user}", flush=True)
        assert tab3_initial_token is None, "FAILURE: Tab 3 leaked an existing session token!"
        assert tab3_initial_user is None, "FAILURE: Tab 3 leaked an existing user profile!"
        print("  [PASSED] Tab 3 has isolated empty sessionStorage (no leak from Tab 1 or Tab 2).", flush=True)
        results['tab_3_storage_isolation'] = "PASSED"

        # Inject Admin session into Tab 3
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, admin_token, json.dumps(admin_user))

        driver.get(f"{BASE_URL}/admin/dashboard")
        time.sleep(2.5)

        admin_url = driver.current_url
        print(f"  Tab 3 URL: {admin_url}", flush=True)
        assert "/admin/dashboard" in admin_url, f"Expected /admin/dashboard, got {admin_url}"

        body_text_tab3 = driver.find_element(By.TAG_NAME, "body").text
        assert "Admin" in body_text_tab3 or "Overview" in body_text_tab3 or "System" in body_text_tab3, "Admin portal indicator missing in Tab 3"
        print("  [PASSED] Tab 3 loaded Admin Dashboard successfully.", flush=True)
        results['tab_3_admin_dashboard'] = "PASSED"

        # =====================================================================
        # PHASE 4: CONCURRENT PERSISTENCE VERIFICATION
        # Verify that switching back to Tab 1 and Tab 2 shows they were NOT overwritten
        # =====================================================================
        print("\n--- Phase 4: Concurrent Multi-Tab Verification ---", flush=True)

        # Switch to Tab 1 (Student)
        driver.switch_to.window(tab_student)
        time.sleep(1)
        t1_user = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        t1_url = driver.current_url
        print(f"  Tab 1 active user: {t1_user.get('username')} | role: {t1_user.get('role')} | URL: {t1_url}", flush=True)
        assert t1_user.get('role') == 'student', f"Tab 1 role corrupted to {t1_user.get('role')}"
        assert "/student" in t1_url, f"Tab 1 URL corrupted to {t1_url}"

        # Switch to Tab 2 (Instructor)
        driver.switch_to.window(tab_instructor)
        time.sleep(1)
        t2_user = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        t2_url = driver.current_url
        print(f"  Tab 2 active user: {t2_user.get('username')} | role: {t2_user.get('role')} | URL: {t2_url}", flush=True)
        assert t2_user.get('role') == 'instructor', f"Tab 2 role corrupted to {t2_user.get('role')}"
        assert "/instructor" in t2_url, f"Tab 2 URL corrupted to {t2_url}"

        # Switch to Tab 3 (Admin)
        driver.switch_to.window(tab_admin)
        time.sleep(1)
        t3_user = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        t3_url = driver.current_url
        print(f"  Tab 3 active user: {t3_user.get('username')} | role: {t3_user.get('role')} | URL: {t3_url}", flush=True)
        assert t3_user.get('role') == 'admin', f"Tab 3 role corrupted to {t3_user.get('role')}"
        assert "/admin" in t3_url, f"Tab 3 URL corrupted to {t3_url}"

        print("  [PASSED] All 3 tabs concurrently hold their distinct roles simultaneously.", flush=True)
        results['concurrent_persistence'] = "PASSED"

        # =====================================================================
        # PHASE 5: INDEPENDENT PAGE REFRESH VERIFICATION
        # Refresh each tab independently and verify each stays on its dashboard with correct session
        # =====================================================================
        print("\n--- Phase 5: Independent Page Refresh Verification ---", flush=True)

        # Refresh Tab 1
        driver.switch_to.window(tab_student)
        driver.refresh()
        time.sleep(2)
        assert "/student/dashboard" in driver.current_url, f"Tab 1 lost dashboard on refresh: {driver.current_url}"
        t1_user_refreshed = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        assert t1_user_refreshed.get('role') == 'student', "Tab 1 lost student role on refresh"
        print("  [PASSED] Tab 1 retained Student session after page refresh.", flush=True)

        # Refresh Tab 2
        driver.switch_to.window(tab_instructor)
        driver.refresh()
        time.sleep(2)
        assert "/instructor/dashboard" in driver.current_url, f"Tab 2 lost dashboard on refresh: {driver.current_url}"
        t2_user_refreshed = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        assert t2_user_refreshed.get('role') == 'instructor', "Tab 2 lost instructor role on refresh"
        print("  [PASSED] Tab 2 retained Instructor session after page refresh.", flush=True)

        # Refresh Tab 3
        driver.switch_to.window(tab_admin)
        driver.refresh()
        time.sleep(2)
        assert "/admin/dashboard" in driver.current_url, f"Tab 3 lost dashboard on refresh: {driver.current_url}"
        t3_user_refreshed = json.loads(driver.execute_script("return sessionStorage.getItem('user');"))
        assert t3_user_refreshed.get('role') == 'admin', "Tab 3 lost admin role on refresh"
        print("  [PASSED] Tab 3 retained Admin session after page refresh.", flush=True)
        results['independent_refreshes'] = "PASSED"

        # =====================================================================
        # PHASE 6: TAB-SCOPED API REQUESTS VERIFICATION
        # In each tab, execute fetch() using that tab's token and verify the backend identifies each user correctly
        # =====================================================================
        print("\n--- Phase 6: Tab-Scoped API Request Execution ---", flush=True)

        # Tab 1: /api/users/profile
        driver.switch_to.window(tab_student)
        profile_res_tab1 = driver.execute_async_script("""
            const done = arguments[arguments.length - 1];
            const token = sessionStorage.getItem('token');
            fetch('/api/users/profile', {
                headers: { 'Authorization': 'Bearer ' + token }
            })
            .then(r => r.json().then(data => done({ status: r.status, data })))
            .catch(err => done({ error: err.toString() }));
        """)
        print(f"  Tab 1 Profile API Status: {profile_res_tab1.get('status')}", flush=True)
        assert profile_res_tab1.get('status') == 200, f"Tab 1 profile call failed: {profile_res_tab1}"
        assert profile_res_tab1['data']['user']['id'] == 8, "Tab 1 received wrong user ID!"
        assert profile_res_tab1['data']['user']['role'] == 'student', "Tab 1 received wrong role!"
        print(f"  Tab 1 verified user: {profile_res_tab1['data']['user']['full_name']} (role: {profile_res_tab1['data']['user']['role']})", flush=True)

        # Tab 2: /api/users/profile
        driver.switch_to.window(tab_instructor)
        profile_res_tab2 = driver.execute_async_script("""
            const done = arguments[arguments.length - 1];
            const token = sessionStorage.getItem('token');
            fetch('/api/users/profile', {
                headers: { 'Authorization': 'Bearer ' + token }
            })
            .then(r => r.json().then(data => done({ status: r.status, data })))
            .catch(err => done({ error: err.toString() }));
        """)
        print(f"  Tab 2 Profile API Status: {profile_res_tab2.get('status')}", flush=True)
        assert profile_res_tab2.get('status') == 200, f"Tab 2 profile call failed: {profile_res_tab2}"
        assert profile_res_tab2['data']['user']['id'] == 26, "Tab 2 received wrong user ID!"
        assert profile_res_tab2['data']['user']['role'] == 'instructor', "Tab 2 received wrong role!"
        print(f"  Tab 2 verified user: {profile_res_tab2['data']['user']['full_name']} (role: {profile_res_tab2['data']['user']['role']})", flush=True)

        # Tab 3: /api/users/profile
        driver.switch_to.window(tab_admin)
        profile_res_tab3 = driver.execute_async_script("""
            const done = arguments[arguments.length - 1];
            const token = sessionStorage.getItem('token');
            fetch('/api/users/profile', {
                headers: { 'Authorization': 'Bearer ' + token }
            })
            .then(r => r.json().then(data => done({ status: r.status, data })))
            .catch(err => done({ error: err.toString() }));
        """)
        print(f"  Tab 3 Profile API Status: {profile_res_tab3.get('status')}", flush=True)
        assert profile_res_tab3.get('status') == 200, f"Tab 3 profile call failed: {profile_res_tab3}"
        assert profile_res_tab3['data']['user']['id'] == 35, "Tab 3 received wrong user ID!"
        assert profile_res_tab3['data']['user']['role'] == 'admin', "Tab 3 received wrong role!"
        print(f"  Tab 3 verified user: {profile_res_tab3['data']['user']['full_name']} (role: {profile_res_tab3['data']['user']['role']})", flush=True)

        # Server-side security test: Student attempting Admin API call
        driver.switch_to.window(tab_student)
        forbidden_res = driver.execute_async_script("""
            const done = arguments[arguments.length - 1];
            const token = sessionStorage.getItem('token');
            fetch('/api/admin/overview', {
                headers: { 'Authorization': 'Bearer ' + token }
            })
            .then(r => done({ status: r.status }))
            .catch(err => done({ error: err.toString() }));
        """)
        print(f"  Student access to /api/admin/overview: HTTP {forbidden_res.get('status')}", flush=True)
        assert forbidden_res.get('status') == 403, f"Expected 403 Forbidden, got {forbidden_res.get('status')}"
        print("  [PASSED] Backend strictly enforces RBAC per tab request token (HTTP 403).", flush=True)
        results['tab_scoped_api_requests'] = "PASSED"

        # =====================================================================
        # PHASE 7: INDEPENDENT NAVIGATION ACROSS TABS
        # =====================================================================
        print("\n--- Phase 7: Independent Navigation Across Tabs ---", flush=True)

        # Tab 1 navigates to /student/subjects
        driver.switch_to.window(tab_student)
        driver.get(f"{BASE_URL}/student/subjects")
        time.sleep(2)
        assert "/student/subjects" in driver.current_url, f"Tab 1 navigation failed: {driver.current_url}"
        print("  [PASSED] Tab 1 navigated to /student/subjects.", flush=True)

        # Tab 2 navigates to /instructor/assessments
        driver.switch_to.window(tab_instructor)
        driver.get(f"{BASE_URL}/instructor/assessments")
        time.sleep(2)
        assert "/instructor/assessments" in driver.current_url, f"Tab 2 navigation failed: {driver.current_url}"
        print("  [PASSED] Tab 2 navigated to /instructor/assessments.", flush=True)

        # Tab 3 navigates to /admin/users
        driver.switch_to.window(tab_admin)
        driver.get(f"{BASE_URL}/admin/users")
        time.sleep(2)
        assert "/admin/users" in driver.current_url, f"Tab 3 navigation failed: {driver.current_url}"
        print("  [PASSED] Tab 3 navigated to /admin/users.", flush=True)
        results['independent_navigation'] = "PASSED"

        # =====================================================================
        # PHASE 8: INDEPENDENT LOGOUT IN TAB 2
        # Tab 2 logs out -> assert Tab 2 is logged out, while Tab 1 & Tab 3 remain authenticated!
        # =====================================================================
        print("\n--- Phase 8: Independent Logout in Tab 2 ---", flush=True)
        driver.switch_to.window(tab_instructor)

        # Perform tab logout in Tab 2
        driver.execute_script("""
            sessionStorage.removeItem('token');
            sessionStorage.removeItem('user');
            window.location.href = '/login';
        """)
        time.sleep(2)

        tab2_logout_url = driver.current_url
        print(f"  Tab 2 URL after logout: {tab2_logout_url}", flush=True)
        assert "/login" in tab2_logout_url, f"Tab 2 not at /login: {tab2_logout_url}"
        tab2_logout_token = driver.execute_script("return sessionStorage.getItem('token');")
        assert tab2_logout_token is None, "Tab 2 token not cleared!"
        print("  [PASSED] Tab 2 logged out cleanly.", flush=True)

        # Now check Tab 1: MUST STILL BE AUTHENTICATED
        driver.switch_to.window(tab_student)
        t1_still_token = driver.execute_script("return sessionStorage.getItem('token');")
        t1_still_user = driver.execute_script("return sessionStorage.getItem('user');")
        print(f"  Tab 1 URL: {driver.current_url}", flush=True)
        print(f"  Tab 1 Token intact: {bool(t1_still_token)}", flush=True)
        assert bool(t1_still_token), "CRITICAL FAILURE: Tab 1 lost session when Tab 2 logged out!"
        assert "/student" in driver.current_url, f"Tab 1 left student portal: {driver.current_url}"
        print("  [PASSED] Tab 1 remains active and authenticated on Student portal.", flush=True)

        # Now check Tab 3: MUST STILL BE AUTHENTICATED
        driver.switch_to.window(tab_admin)
        t3_still_token = driver.execute_script("return sessionStorage.getItem('token');")
        t3_still_user = driver.execute_script("return sessionStorage.getItem('user');")
        print(f"  Tab 3 URL: {driver.current_url}", flush=True)
        print(f"  Tab 3 Token intact: {bool(t3_still_token)}", flush=True)
        assert bool(t3_still_token), "CRITICAL FAILURE: Tab 3 lost session when Tab 2 logged out!"
        assert "/admin" in driver.current_url, f"Tab 3 left admin portal: {driver.current_url}"
        print("  [PASSED] Tab 3 remains active and authenticated on Admin portal.", flush=True)
        results['independent_logout'] = "PASSED"

        # =====================================================================
        # SUMMARY
        # =====================================================================
        print("\n" + "="*80, flush=True)
        print("ALL MULTI-TAB SESSION ISOLATION TESTS PASSED (100%)", flush=True)
        print("="*80, flush=True)
        for check, outcome in results.items():
            print(f"  {check:<30}: {outcome}", flush=True)

        return True

    finally:
        driver.quit()

if __name__ == '__main__':
    success = run_multitab_session_test()
    sys.exit(0 if success else 1)
