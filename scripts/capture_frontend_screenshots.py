import os
import sys
import time
import json
import uuid
import jwt
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.app import create_app
from backend.models.user import User, UserSession
from backend.extensions import db

app = create_app()
output_dir = os.path.abspath("Frontend_Screenshots")
os.makedirs(output_dir, exist_ok=True)

def get_auth_token_for_role(role_name='student'):
    with app.app_context():
        user = User.query.filter_by(role=role_name, is_active=True).first()
        if not user:
            raise ValueError(f"No active user found with role {role_name}")
        session = UserSession.query.filter_by(user_id=user.id, is_active=True).first()
        if not session:
            session = UserSession(
                user_id=user.id,
                session_id=uuid.uuid4().hex,
                ip_address='127.0.0.1',
                user_agent='selenium-reporter',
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
            'exp': datetime.utcnow() + timedelta(hours=4)
        }
        token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        return token, user.to_dict(), sess_id, user

def capture_screenshots():
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument('--window-size=1280,800')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')

    driver = webdriver.Chrome(options=opts)
    try:
        # 1. Login Page (Public)
        print("Capturing 01_login_page.png...")
        driver.get('http://localhost:5173/login')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "01_login_page.png"))

        # Student pages
        token_s, user_dict_s, sess_s, _ = get_auth_token_for_role('student')
        driver.get('http://localhost:5173/')
        time.sleep(1)
        driver.execute_script(f"""
            sessionStorage.setItem('token', '{token_s}');
            sessionStorage.setItem('refresh_token', '{token_s}');
            sessionStorage.setItem('user', JSON.stringify({json.dumps(user_dict_s)}));
            sessionStorage.setItem('session_id', '{sess_s}');
        """)

        # 2. Student Dashboard
        print("Capturing 02_student_dashboard.png...")
        driver.get('http://localhost:5173/student/dashboard')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "02_student_dashboard.png"))

        # 3. Student Difficulty Analysis / Topics
        print("Capturing 03_student_difficulty_analysis.png...")
        driver.get('http://localhost:5173/student/topics')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "03_student_difficulty_analysis.png"))

        # 4. Student Recommendations
        print("Capturing 04_student_recommendations.png...")
        driver.get('http://localhost:5173/student/recommendations')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "04_student_recommendations.png"))

        # 5. Student Progress
        print("Capturing 05_student_progress.png...")
        driver.get('http://localhost:5173/student/progress')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "05_student_progress.png"))

        # Instructor pages
        token_i, user_dict_i, sess_i, _ = get_auth_token_for_role('instructor')
        driver.get('http://localhost:5173/')
        time.sleep(1)
        driver.execute_script(f"""
            sessionStorage.setItem('token', '{token_i}');
            sessionStorage.setItem('refresh_token', '{token_i}');
            sessionStorage.setItem('user', JSON.stringify({json.dumps(user_dict_i)}));
            sessionStorage.setItem('session_id', '{sess_i}');
        """)

        # 6. Instructor Dashboard
        print("Capturing 06_instructor_dashboard.png...")
        driver.get('http://localhost:5173/instructor/dashboard')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "06_instructor_dashboard.png"))

        # 7. Instructor Subjects
        print("Capturing 07_instructor_subjects.png...")
        driver.get('http://localhost:5173/instructor/subjects')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "07_instructor_subjects.png"))

        # 8. Instructor Assessments
        print("Capturing 08_instructor_assessments.png...")
        driver.get('http://localhost:5173/instructor/assessments')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "08_instructor_assessments.png"))

        # 9. Instructor Alerts
        print("Capturing 09_instructor_alerts.png...")
        driver.get('http://localhost:5173/instructor/alerts')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "09_instructor_alerts.png"))

        # Admin pages
        token_a, user_dict_a, sess_a, _ = get_auth_token_for_role('admin')
        driver.get('http://localhost:5173/')
        time.sleep(1)
        driver.execute_script(f"""
            sessionStorage.setItem('token', '{token_a}');
            sessionStorage.setItem('refresh_token', '{token_a}');
            sessionStorage.setItem('user', JSON.stringify({json.dumps(user_dict_a)}));
            sessionStorage.setItem('session_id', '{sess_a}');
        """)

        # 10. Admin Dashboard
        print("Capturing 10_admin_dashboard.png...")
        driver.get('http://localhost:5173/admin/dashboard')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "10_admin_dashboard.png"))

        # 11. Admin Users
        print("Capturing 11_admin_users.png...")
        driver.get('http://localhost:5173/admin/users')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "11_admin_users.png"))

        # 12. Admin Models
        print("Capturing 12_admin_models.png...")
        driver.get('http://localhost:5173/admin/models')
        time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "12_admin_models.png"))

        print("\nAll frontend screenshots captured successfully!")
    finally:
        driver.quit()

if __name__ == '__main__':
    capture_screenshots()

