import os
import sys
import time
import json
import jwt
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

# Reconfigure stdout for utf-8
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from backend.app import create_app
from backend.models.user import User, UserSession

app = create_app()
with app.app_context():
    user = User.query.get(8) # s_v_padmavathi2005
    session = UserSession.query.filter_by(user_id=8, is_active=True).first()
    if not session:
        session = UserSession(
            user_id=8,
            session_id='test_live_browser_sess',
            ip_address='127.0.0.1',
            user_agent='selenium',
            is_active=True,
            created_at=datetime.utcnow(),
            last_activity=datetime.utcnow()
        )
        from backend.extensions import db
        db.session.add(session)
        db.session.commit()
    else:
        session.last_activity = datetime.utcnow()
        from backend.extensions import db
        db.session.commit()

    payload = {
        'sub': str(user.id),
        'user_id': user.id,
        'email': user.email,
        'role': user.role,
        'session_id': session.session_id,
        'exp': datetime.utcnow() + timedelta(hours=2)
    }
    token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
    user_dict = user.to_dict()

print('Starting headless Chrome...')
opts = Options()
opts.add_argument('--headless=new')
opts.add_argument('--window-size=1440,900')
opts.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
driver = webdriver.Chrome(options=opts)

try:
    driver.get('http://localhost:5173/')
    time.sleep(1.5)

    driver.execute_script('''
        sessionStorage.setItem('token', arguments[0]);
        sessionStorage.setItem('user', arguments[1]);
        sessionStorage.setItem('session_id', arguments[2]);
    ''', token, json.dumps(user_dict), session.session_id)

    driver.get('http://localhost:5173/chat')
    time.sleep(3)

    print('Current URL:', driver.current_url)

    # 1. Verify Application Sidebar
    sidebars = driver.find_elements(By.CSS_SELECTOR, 'aside[aria-label="Application Sidebar"]')
    print(f'1. Application Sidebar count: {len(sidebars)} (Found: {len(sidebars) > 0})')

    # 2. Check tab headers
    tabs_text = driver.find_element(By.TAG_NAME, 'body').text
    has_chats = 'Chats' in tabs_text
    has_available_users = 'Available Users' in tabs_text
    print(f'2. Headings clean: "Chats" present={has_chats}, "Available Users" present={has_available_users}')

    # 3. Check filter tabs (All, Unread, Groups)
    has_all = 'All' in tabs_text
    has_unread = 'Unread' in tabs_text
    has_groups = 'Groups' in tabs_text
    print(f'3. Filter tabs: All={has_all}, Unread={has_unread}, Groups={has_groups}')

    # 4. Click conversation with Jaya
    conv_items = driver.find_elements(By.XPATH, "//*[contains(text(), 'Jaya')]")
    print(f'4. Found Jaya conversation elements: {len(conv_items)}')
    if conv_items:
        conv_items[0].click()
        time.sleep(3.5)

    # 5. Check images rendered in chat conversation
    imgs = driver.find_elements(By.CSS_SELECTOR, 'img')
    print(f'5. Images rendered on page: {len(imgs)}')
    for i, img in enumerate(imgs):
        src = img.get_attribute('src') or ''
        nw = driver.execute_script('return arguments[0].naturalWidth;', img)
        nh = driver.execute_script('return arguments[0].naturalHeight;', img)
        print(f'   - Image {i}: dimensions={nw}x{nh}, src={src[:85]}...')

    # 6. Check for error fallback cards
    error_cards = driver.find_elements(By.XPATH, "//*[contains(text(), 'preview unavailable') or contains(text(), 'Retry Image')]")
    print(f'6. Error cards found on screen: {len(error_cards)}')

    # 7. Take screenshot
    artifact_dir = r'C:\Users\LENOVO\.gemini\antigravity\brain\37b983bf-479e-4e80-ab2b-01814e67b143'
    screenshot_file = os.path.join(artifact_dir, 'chat_screen_verified.png')
    driver.save_screenshot(screenshot_file)
    print(f'7. Screenshot saved to: {screenshot_file}')

    # 8. Console logs
    print('\n--- Browser Console Logs ---')
    for log in driver.get_log('browser'):
        if log['level'] in ['WARNING', 'SEVERE']:
            print(f"[{log['level']}] {log['message']}")

finally:
    driver.quit()
