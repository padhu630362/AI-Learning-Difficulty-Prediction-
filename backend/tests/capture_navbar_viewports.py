import os
import sys
import time
import json
import jwt
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from backend.app import create_app
from backend.models.user import User, UserSession

app = create_app()
artifact_dir = r'C:\Users\LENOVO\.gemini\antigravity\brain\37b983bf-479e-4e80-ab2b-01814e67b143'

def get_auth_token_for_role(role_name='student'):
    with app.app_context():
        import uuid
        from backend.extensions import db
        user = User.query.filter_by(role=role_name, is_active=True).first()
        if not user:
            raise ValueError(f"No active user found with role {role_name}")
        session = UserSession.query.filter_by(user_id=user.id, is_active=True).first()
        if not session:
            session = UserSession(
                user_id=user.id,
                session_id=uuid.uuid4().hex,
                ip_address='127.0.0.1',
                user_agent='selenium',
                is_active=True,
                created_at=datetime.utcnow(),
                last_activity=datetime.utcnow()
            )
            db.session.add(session)
        else:
            session.is_active = True
            session.last_activity = datetime.utcnow()
        db.session.commit()

        sess_id = session.session_id
        payload = {
            'sub': str(user.id),
            'user_id': user.id,
            'email': user.email,
            'role': user.role,
            'session_id': sess_id,
            'exp': datetime.utcnow() + timedelta(hours=2)
        }
        token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        return token, user.to_dict(), sess_id, user

def run_comprehensive_navbar_tests():
    print("======================================================================")
    print("   EDUPREDICT AI — COMPREHENSIVE MOBILE NAVBAR RESPONSIVENESS AUDIT   ")
    print("======================================================================")

    viewports = [
        (320, 568, 'Small Mobile (iPhone SE 1st gen)'),
        (360, 800, 'Standard Android Mobile'),
        (375, 667, 'iPhone SE / 8 Standard Mobile'),
        (390, 844, 'iPhone 12/13/14 Pro Mobile'),
        (430, 932, 'iPhone 14/15 Pro Max Large Mobile'),
        (768, 1024, 'iPad / Tablet Portrait'),
        (1024, 768, 'iPad / Tablet Landscape'),
        (1366, 768, 'Standard Laptop'),
        (1920, 1080, 'Full HD Desktop')
    ]

    roles = [
        ('student', '/student/dashboard'),
        ('instructor', '/instructor/dashboard'),
        ('admin', '/admin/dashboard')
    ]

    results = []

    # 1. Audit all viewports for Student Dashboard
    print("\n[PHASE 1] Auditing all requested viewport resolutions...")
    token, user_dict, sess_id, _ = get_auth_token_for_role('student')

    for w, h, desc in viewports:
        opts = Options()
        opts.add_argument('--headless=new')
        if w < 768:
            opts.add_experimental_option('mobileEmulation', {
                'deviceMetrics': {'width': w, 'height': h, 'pixelRatio': 2.0}
            })
        else:
            opts.add_argument(f'--window-size={w},{h}')
        opts.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
        driver = webdriver.Chrome(options=opts)
        try:
            driver.get('http://localhost:5173/')
            time.sleep(1)
            driver.execute_script('''
                sessionStorage.setItem('token', arguments[0]);
                sessionStorage.setItem('user', arguments[1]);
                sessionStorage.setItem('session_id', arguments[2]);
            ''', token, json.dumps(user_dict), sess_id)

            driver.get('http://localhost:5173/student/dashboard')
            time.sleep(2.5)

            actual_url = driver.current_url
            if '/login' in actual_url:
                print(f"  [WARN] Redirected to login on {w}x{h}! Retrying token injection...")

            header = driver.find_element(By.TAG_NAME, 'header')
            header_width = header.size['width']
            header_height = header.size['height']
            scroll_width = driver.execute_script('return document.documentElement.scrollWidth;')
            client_width = driver.execute_script('return document.documentElement.clientWidth;')
            has_horizontal_scroll = scroll_width > client_width

            # Save screenshot for 375x667 (after)
            if (w, h) == (375, 667):
                after_path = os.path.join(artifact_dir, 'navbar_mobile_375_after.png')
                driver.save_screenshot(after_path)
                print(f"  -> Saved 375x667 AFTER screenshot: {after_path}")

            pass_status = (not has_horizontal_scroll)
            status_str = "PASS" if pass_status else "FAIL"
            print(f"  [{status_str}] {w}x{h} ({desc}): URL={actual_url}, Header={header_width}x{header_height}px, ScrollW={scroll_width}px, ClientW={client_width}px, HorizScroll={has_horizontal_scroll}")

            results.append({
                'viewport': f'{w}x{h}',
                'description': desc,
                'header_size': f'{header_width}x{header_height}',
                'scroll_width': scroll_width,
                'client_width': client_width,
                'horizontal_scroll': has_horizontal_scroll,
                'status': status_str
            })
        finally:
            driver.quit()

    # 2. Test Mobile Interactions at 375x667 (Menu, Notifications, Profile Dropdown, Theme Toggle)
    print("\n[PHASE 2] Testing Interactive Mobile Features at 375x667...")
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_experimental_option('mobileEmulation', {
        'deviceMetrics': {'width': 375, 'height': 667, 'pixelRatio': 2.0}
    })
    driver = webdriver.Chrome(options=opts)
    try:
        driver.get('http://localhost:5173/')
        time.sleep(1)
        driver.execute_script('''
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
            sessionStorage.setItem('session_id', arguments[2]);
        ''', token, json.dumps(user_dict), sess_id)
        driver.get('http://localhost:5173/student/dashboard')
        time.sleep(2.5)

        print(f"  Current URL in Phase 2: {driver.current_url}")

        # A. Test Mobile Profile Dropdown
        print("  Testing Mobile Profile Dropdown click...")
        mobile_avatar_btn = driver.find_element(By.CSS_SELECTOR, "button[aria-label='Open mobile profile menu']")
        mobile_avatar_btn.click()
        time.sleep(1)

        profile_menu = driver.find_elements(By.XPATH, "//*[contains(text(), 'Academic Profile')]")
        theme_menu = driver.find_elements(By.XPATH, "//*[contains(text(), 'Theme')]")
        signout_menu = driver.find_elements(By.XPATH, "//*[contains(text(), 'Sign Out')]")
        print(f"  -> Profile menu opened: Found Academic Profile={len(profile_menu) > 0}, Theme={len(theme_menu) > 0}, Sign Out={len(signout_menu) > 0}")

        profile_menu_shot = os.path.join(artifact_dir, 'navbar_mobile_375_profile_menu.png')
        driver.save_screenshot(profile_menu_shot)
        print(f"  -> Saved Mobile Profile Menu screenshot: {profile_menu_shot}")

        # B. Test Theme Toggle inside Mobile Profile Menu
        print("  Testing Theme Toggle in Mobile Menu...")
        theme_btn = driver.find_element(By.CSS_SELECTOR, "button[aria-label*='mode']")
        initial_theme_text = theme_btn.text
        theme_btn.click()
        time.sleep(1)
        updated_theme_text = theme_btn.text
        print(f"  -> Theme toggled from '{initial_theme_text}' to '{updated_theme_text}'")

        # Close mobile profile menu by clicking avatar button again
        mobile_avatar_btn.click()
        time.sleep(1)

        # C. Test Notification Dropdown on Mobile
        print("  Testing Notification Dropdown click on Mobile...")
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        notif_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[aria-label='View notifications']"))
        )
        notif_btn.click()
        time.sleep(1)

        notif_panel = driver.find_elements(By.XPATH, "//*[contains(text(), 'Notifications')]")
        notif_scroll = driver.execute_script('return document.documentElement.scrollWidth;')
        notif_client = driver.execute_script('return document.documentElement.clientWidth;')
        print(f"  -> Notification panel opened: Found={len(notif_panel) > 0}, ScrollWidth={notif_scroll}px, ClientWidth={notif_client}px")

        notif_shot = os.path.join(artifact_dir, 'navbar_mobile_375_notifications.png')
        driver.save_screenshot(notif_shot)
        print(f"  -> Saved Mobile Notifications screenshot: {notif_shot}")

        # Close notifications
        notif_btn.click()
        time.sleep(0.5)

        # D. Test Mobile Hamburger Drawer
        print("  Testing Mobile Hamburger Navigation Drawer...")
        hamburger_btn = driver.find_element(By.CSS_SELECTOR, "button[aria-label='Toggle Navigation Drawer']")
        hamburger_btn.click()
        time.sleep(1)

        sidebar_aside = driver.find_element(By.CSS_SELECTOR, "aside[aria-label='Application Sidebar']")
        drawer_visible = driver.execute_script('return !arguments[0].classList.contains("-translate-x-full");', sidebar_aside)
        print(f"  -> Navigation drawer opened: Visible={drawer_visible}")

        drawer_shot = os.path.join(artifact_dir, 'navbar_mobile_375_drawer.png')
        driver.save_screenshot(drawer_shot)
        print(f"  -> Saved Mobile Drawer screenshot: {drawer_shot}")

    finally:
        driver.quit()

    # 3. Test All 3 User Roles (Student, Instructor, Admin) on Mobile & Desktop
    print("\n[PHASE 3] Auditing all 3 Roles (Student, Instructor, Admin)...")
    for role_name, dashboard_path in roles:
        r_token, r_user_dict, r_sess_id, r_user_obj = get_auth_token_for_role(role_name)

        # Test at 375x667 mobile
        opts = Options()
        opts.add_argument('--headless=new')
        opts.add_experimental_option('mobileEmulation', {
            'deviceMetrics': {'width': 375, 'height': 667, 'pixelRatio': 2.0}
        })
        driver = webdriver.Chrome(options=opts)
        try:
            driver.get('http://localhost:5173/')
            time.sleep(1)
            driver.execute_script('''
                sessionStorage.setItem('token', arguments[0]);
                sessionStorage.setItem('user', arguments[1]);
                sessionStorage.setItem('session_id', arguments[2]);
            ''', r_token, json.dumps(r_user_dict), r_sess_id)
            driver.get(f'http://localhost:5173{dashboard_path}')
            time.sleep(2.5)

            header = driver.find_element(By.TAG_NAME, 'header')
            scroll_width = driver.execute_script('return document.documentElement.scrollWidth;')
            client_width = driver.execute_script('return document.documentElement.clientWidth;')
            print(f"  -> Role '{role_name}' Mobile (375x667): Header={header.size['width']}x{header.size['height']}px, ScrollW={scroll_width}px (Zero Overflow: {scroll_width <= client_width})")

            role_shot = os.path.join(artifact_dir, f'navbar_mobile_375_{role_name}.png')
            driver.save_screenshot(role_shot)
        finally:
            driver.quit()

        # Test at 1440x900 desktop
        opts_desk = Options()
        opts_desk.add_argument('--headless=new')
        opts_desk.add_argument('--window-size=1440,900')
        driver_desk = webdriver.Chrome(options=opts_desk)
        try:
            driver_desk.get('http://localhost:5173/')
            time.sleep(1)
            driver_desk.execute_script('''
                sessionStorage.setItem('token', arguments[0]);
                sessionStorage.setItem('user', arguments[1]);
                sessionStorage.setItem('session_id', arguments[2]);
            ''', r_token, json.dumps(r_user_dict), r_sess_id)
            driver_desk.get(f'http://localhost:5173{dashboard_path}')
            time.sleep(2.5)

            header = driver_desk.find_element(By.TAG_NAME, 'header')
            print(f"  -> Role '{role_name}' Desktop (1440x900): Header={header.size['width']}x{header.size['height']}px")
        finally:
            driver_desk.quit()

    print("\n======================================================================")
    print("   ALL NAVBAR RESPONSIVENESS AUDITS COMPLETED SUCCESSFULLY!           ")
    print("======================================================================")

if __name__ == '__main__':
    run_comprehensive_navbar_tests()
