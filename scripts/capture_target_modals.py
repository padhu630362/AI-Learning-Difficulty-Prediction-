import os
import sys
import time
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.app import create_app
from backend.models.user import User, UserSession
import jwt
from datetime import datetime, timedelta

app = create_app()
output_dir = os.path.abspath("frontend/report/screenshots")

def get_token_for(role='instructor'):
    with app.app_context():
        user = User.query.filter_by(role=role, is_active=True).first()
        sess = UserSession.query.filter_by(user_id=user.id, is_active=True).first()
        sess_id = sess.session_id if sess else "test-session"
        payload = {
            'sub': str(user.id),
            'user_id': user.id,
            'email': user.email,
            'role': user.role,
            'session_id': sess_id,
            'exp': datetime.utcnow() + timedelta(hours=6)
        }
        token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        return token, user.to_dict(), sess_id

def capture_modals():
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1366,800')
    driver = webdriver.Chrome(options=opts)
    
    try:
        # 1. Capture Smart PDF Import Modal via URL parameter ?import=pdf
        token, udict, sess_id = get_token_for('instructor')
        driver.get('http://127.0.0.1:5173/')
        time.sleep(1)
        driver.execute_script(f"""
            sessionStorage.setItem('token', '{token}');
            sessionStorage.setItem('user', JSON.stringify({json.dumps(udict)}));
            sessionStorage.setItem('session_id', '{sess_id}');
        """)
        driver.get('http://127.0.0.1:5173/instructor/subjects?import=pdf')
        time.sleep(2.5)
        
        pdf_path = os.path.join(output_dir, "smart_pdf_import_modal.png")
        driver.save_screenshot(pdf_path)
        print("Captured smart_pdf_import_modal.png successfully!")

        # 2. Capture Practice Quiz Modal on Student Portal
        stoken, sudict, ssess_id = get_token_for('student')
        driver.get('http://127.0.0.1:5173/')
        time.sleep(1)
        driver.execute_script(f"""
            sessionStorage.setItem('token', '{stoken}');
            sessionStorage.setItem('user', JSON.stringify({json.dumps(sudict)}));
            sessionStorage.setItem('session_id', '{ssess_id}');
        """)
        driver.get('http://127.0.0.1:5173/student/subjects')
        time.sleep(2.5)
        
        # Click on a subject first to load topics
        subj_cards = driver.find_elements(By.XPATH, "//div[contains(@class, 'cursor-pointer') and contains(., 'Data Structures')]")
        if subj_cards:
            subj_cards[0].click()
            time.sleep(1.5)
            
        quiz_btns = driver.find_elements(By.XPATH, "//button[contains(., 'AI Practice Quiz')]")
        if quiz_btns:
            driver.execute_script("arguments[0].scrollIntoView(true);", quiz_btns[0])
            time.sleep(0.5)
            quiz_btns[0].click()
            time.sleep(1.5)
            quiz_path = os.path.join(output_dir, "08_practice_quiz_modal.png")
            driver.save_screenshot(quiz_path)
            print("Captured 08_practice_quiz_modal.png successfully!")
        else:
            print("AI Practice Quiz button not found after clicking subject card")

    finally:
        driver.quit()

if __name__ == '__main__':
    capture_modals()
