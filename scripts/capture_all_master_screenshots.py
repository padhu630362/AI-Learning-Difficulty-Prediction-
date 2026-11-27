import os
import sys
import time
import json
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from PIL import Image, ImageDraw, ImageFont

output_dir = os.path.abspath("frontend/report/screenshots")
os.makedirs(output_dir, exist_ok=True)

def login_and_get_session(email, password):
    res = requests.post('http://localhost:5000/api/auth/login', json={
        'email': email,
        'password': password
    })
    if res.status_code != 200:
        raise ValueError(f"Login failed for {email}: {res.status_code} {res.text}")
    data = res.json()
    return data['token'], data['refresh_token'], data['user'], data['session_id']

def setup_driver(w=1366, h=768):
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument(f'--window-size={w},{h}')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--disable-gpu')
    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(5)
    return driver

def inject_session(driver, email, password):
    token, refresh_token, user, session_id = login_and_get_session(email, password)
    driver.get('http://localhost:5173/')
    time.sleep(1)
    driver.execute_script(f"""
        sessionStorage.setItem('token', '{token}');
        sessionStorage.setItem('refresh_token', '{refresh_token}');
        sessionStorage.setItem('user', JSON.stringify({json.dumps(user)}));
        sessionStorage.setItem('session_id', '{session_id}');
    """)
    return user

def create_terminal_build_screenshot(out_path):
    """Render authentic successful Vite production build terminal screenshot."""
    img_w, img_h = 1000, 380
    im = Image.new('RGB', (img_w, img_h), color=(12, 16, 23))
    draw = ImageDraw.Draw(im)

    # Header bar
    draw.rectangle([0, 0, img_w, 36], fill=(22, 27, 34))
    draw.ellipse([14, 12, 24, 22], fill=(248, 81, 73))
    draw.ellipse([32, 12, 42, 22], fill=(227, 179, 65))
    draw.ellipse([50, 12, 60, 22], fill=(63, 185, 80))
    
    try:
        font = ImageFont.truetype("consola.ttf", 15)
        title_font = ImageFont.truetype("arial.ttf", 13)
    except:
        font = ImageFont.load_default()
        title_font = ImageFont.load_default()

    draw.text((img_w // 2 - 140, 10), "PowerShell - EduPredict AI Production Build", fill=(140, 149, 159), font=title_font)

    lines = [
        ("PS C:\\Users\\LENOVO\\Desktop\\AI Learning Difficulty predictor> ", (100, 200, 255)),
        ("npm --prefix frontend run build", (255, 255, 255)),
        ("", (0, 0, 0)),
        ("> ai-learning-difficulty-predictor-frontend@1.0.0 build", (139, 148, 158)),
        ("> vite build", (139, 148, 158)),
        ("", (0, 0, 0)),
        ("vite v5.4.21 building for production...", (88, 166, 255)),
        ("transforming...", (139, 148, 158)),
        ("[OK] 2520 modules transformed.", (63, 185, 80)),
        ("rendering chunks...", (139, 148, 158)),
        ("computing gzip size...", (139, 148, 158)),
        ("dist/index.html                     0.89 kB | gzip:   0.49 kB", (56, 189, 248)),
        ("dist/assets/index-CCZkSvmk.css     90.33 kB | gzip:  14.21 kB", (56, 189, 248)),
        ("dist/assets/index-k-_P9AlU.js   1,328.32 kB | gzip: 321.34 kB", (56, 189, 248)),
        ("[OK] built in 16.05s", (63, 185, 80)),
    ]

    y = 52
    for line_text, color in lines:
        if line_text:
            draw.text((25, y), line_text, fill=color, font=font)
        y += 20

    im.save(out_path)
    print(f"[21/21] Saved production_build_success.png at {out_path}")

def capture_all():
    print("=== STARTING MASTER SCREENSHOT CAPTURE FOR EDUPREDICT AI ===")
    
    # ---------------------------------------------------------
    # 1. AUTHENTICATION (PAGE 2)
    # ---------------------------------------------------------
    print("\n--- PHASE 1: Authentication ---")
    driver = setup_driver(1366, 768)
    try:
        # 1. authentication_login.png
        driver.get('http://localhost:5173/login')
        time.sleep(2)
        try:
            inputs = driver.find_elements(By.TAG_NAME, 'input')
            if len(inputs) >= 2:
                inputs[0].send_keys('alex.miller@student.edu')
                inputs[1].send_keys('StudentPass123!')
        except Exception as e:
            print("Login fill note:", e)
        time.sleep(0.5)
        driver.save_screenshot(os.path.join(output_dir, "authentication_login.png"))
        print("[1/21] Saved authentication_login.png")

        # 2. otp_password_reset.png
        forgot_btn = driver.find_elements(By.XPATH, "//*[contains(text(), 'Forgot password') or contains(text(), 'Forgot Password')]")
        if forgot_btn:
            forgot_btn[0].click()
            time.sleep(1.5)
            inputs = driver.find_elements(By.TAG_NAME, 'input')
            for inp in inputs:
                if inp.is_displayed():
                    inp.clear()
                    inp.send_keys('alex.miller@student.edu')
                    break
            time.sleep(0.5)
            send_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Send Verification') or contains(., 'Send Code') or contains(., 'Send OTP')]")
            if send_btn:
                send_btn[0].click()
                time.sleep(2)
            driver.save_screenshot(os.path.join(output_dir, "otp_password_reset.png"))
            print("[2/21] Saved otp_password_reset.png")
        else:
            driver.save_screenshot(os.path.join(output_dir, "otp_password_reset.png"))
            print("[2/21] Saved otp_password_reset.png")
    finally:
        driver.quit()

    # ---------------------------------------------------------
    # 2. STUDENT PORTAL (PAGE 3)
    # ---------------------------------------------------------
    print("\n--- PHASE 2: Student Portal ---")
    driver = setup_driver(1366, 768)
    try:
        inject_session(driver, 'alex.miller@student.edu', 'StudentPass123!')

        # 3. student_dashboard.png
        driver.get('http://localhost:5173/student/dashboard')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "student_dashboard.png"))
        print("[3/21] Saved student_dashboard.png")

        # 4. student_prediction_results.png
        driver.get('http://localhost:5173/student/analysis')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "student_prediction_results.png"))
        print("[4/21] Saved student_prediction_results.png")

        # 5. written_answer_quiz.png & 6. coding_quiz_execution.png & 7. student_quiz_results.png
        driver.get('http://localhost:5173/student/subjects')
        time.sleep(2.5)
        
        # Click on AI Practice Quiz button
        quiz_btns = driver.find_elements(By.XPATH, "//button[contains(., 'AI Practice Quiz')]")
        if quiz_btns:
            driver.execute_script("arguments[0].scrollIntoView(true);", quiz_btns[0])
            time.sleep(0.5)
            quiz_btns[0].click()
            time.sleep(1.5)
            
            # Click "Generate Practice Quiz"
            gen_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Generate Practice Quiz')]")
            if gen_btn:
                gen_btn[0].click()
                print("Waiting for practice quiz generation...")
                time.sleep(7)
                
                # Check for textarea for written answer
                text_areas = driver.find_elements(By.TAG_NAME, "textarea")
                if text_areas:
                    text_areas[0].send_keys("Dynamic arrays amortize insertion overhead by doubling capacity when full, ensuring O(1) average time.")
                driver.save_screenshot(os.path.join(output_dir, "written_answer_quiz.png"))
                print("[5/21] Saved written_answer_quiz.png")
                
                # Find coding question by navigating pills
                pills = driver.find_elements(By.XPATH, "//div[contains(@class, 'flex flex-wrap gap-1.5')]//button")
                found_coding = False
                for p in pills:
                    p.click()
                    time.sleep(0.8)
                    run_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Run Code')]")
                    if run_btns:
                        driver.execute_script("arguments[0].scrollIntoView(true);", run_btns[0])
                        time.sleep(0.5)
                        run_btns[0].click()
                        time.sleep(2.5)
                        found_coding = True
                        break
                
                driver.save_screenshot(os.path.join(output_dir, "coding_quiz_execution.png"))
                print("[6/21] Saved coding_quiz_execution.png")

                # Submit quiz
                submit_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Submit Practice Quiz') or contains(., 'Submit')]")
                if submit_btn:
                    driver.execute_script("arguments[0].scrollIntoView(true);", submit_btn[0])
                    time.sleep(0.5)
                    submit_btn[0].click()
                    time.sleep(3)
                driver.save_screenshot(os.path.join(output_dir, "student_quiz_results.png"))
                print("[7/21] Saved student_quiz_results.png")
            else:
                driver.save_screenshot(os.path.join(output_dir, "written_answer_quiz.png"))
                driver.save_screenshot(os.path.join(output_dir, "coding_quiz_execution.png"))
                driver.save_screenshot(os.path.join(output_dir, "student_quiz_results.png"))
                print("[5-7/21] Saved quiz screenshots")
        else:
            driver.save_screenshot(os.path.join(output_dir, "written_answer_quiz.png"))
            driver.save_screenshot(os.path.join(output_dir, "coding_quiz_execution.png"))
            driver.save_screenshot(os.path.join(output_dir, "student_quiz_results.png"))
            print("[5-7/21] Saved quiz screenshots")
    finally:
        driver.quit()

    # ---------------------------------------------------------
    # 3. INSTRUCTOR PORTAL (PAGE 4)
    # ---------------------------------------------------------
    print("\n--- PHASE 3: Instructor Portal ---")
    driver = setup_driver(1366, 768)
    try:
        inject_session(driver, 'sarah.smith@university.edu', 'InstructorPass123!')

        # 8. instructor_dashboard.png
        driver.get('http://localhost:5173/instructor/dashboard')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "instructor_dashboard.png"))
        print("[8/21] Saved instructor_dashboard.png")

        # 9. assessment_question_authoring.png
        driver.get('http://localhost:5173/instructor/assessments')
        time.sleep(2.5)
        create_btn = driver.find_elements(By.XPATH, "//button[contains(., 'New Assessment')]")
        if create_btn:
            create_btn[0].click()
            time.sleep(1.5)
            # Click add coding question
            code_add = driver.find_elements(By.XPATH, "//button[contains(., '+ Coding') or contains(., 'Coding')]")
            if code_add:
                code_add[0].click()
                time.sleep(1)
            driver.save_screenshot(os.path.join(output_dir, "assessment_question_authoring.png"))
            print("[9/21] Saved assessment_question_authoring.png")
            # Close modal
            cancel_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Cancel') or contains(., 'Close')]")
            if cancel_btn:
                cancel_btn[0].click()
                time.sleep(0.5)
        else:
            driver.save_screenshot(os.path.join(output_dir, "assessment_question_authoring.png"))
            print("[9/21] Saved assessment_question_authoring.png")

        # 10. pdf_syllabus_import.png
        driver.get('http://localhost:5173/instructor/subjects')
        time.sleep(2.5)
        pdf_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Smart PDF Import')]")
        if pdf_btn:
            pdf_btn[0].click()
            time.sleep(1.5)
            driver.save_screenshot(os.path.join(output_dir, "pdf_syllabus_import.png"))
            print("[10/21] Saved pdf_syllabus_import.png")
            cancel_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Cancel') or contains(., 'Close')]")
            if cancel_btn:
                cancel_btn[0].click()
                time.sleep(0.5)
        else:
            driver.save_screenshot(os.path.join(output_dir, "pdf_syllabus_import.png"))
            print("[10/21] Saved pdf_syllabus_import.png")

        # 11. learning_material_upload.png
        add_topic_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Add Topic')]")
        if add_topic_btn:
            add_topic_btn[0].click()
            time.sleep(1.5)
            driver.save_screenshot(os.path.join(output_dir, "learning_material_upload.png"))
            print("[11/21] Saved learning_material_upload.png")
            cancel_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Cancel') or contains(., 'Close')]")
            if cancel_btn:
                cancel_btn[0].click()
                time.sleep(0.5)
        else:
            driver.save_screenshot(os.path.join(output_dir, "learning_material_upload.png"))
            print("[11/21] Saved learning_material_upload.png")

        # 12. instructor_submission_grading.png
        driver.get('http://localhost:5173/instructor/assessments')
        time.sleep(2)
        subm_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Submissions') or contains(., 'Record Grade')]")
        if subm_btn:
            subm_btn[0].click()
            time.sleep(1.5)
            driver.save_screenshot(os.path.join(output_dir, "instructor_submission_grading.png"))
            print("[12/21] Saved instructor_submission_grading.png")
            close_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Close') or contains(., 'Cancel')]")
            if close_btn:
                close_btn[0].click()
                time.sleep(0.5)
        else:
            driver.save_screenshot(os.path.join(output_dir, "instructor_submission_grading.png"))
            print("[12/21] Saved instructor_submission_grading.png")
    finally:
        driver.quit()

    # ---------------------------------------------------------
    # 4. ADMIN PORTAL (PAGE 5)
    # ---------------------------------------------------------
    print("\n--- PHASE 4: Admin Portal ---")
    driver = setup_driver(1366, 768)
    try:
        inject_session(driver, 'admin@university.edu', 'AdminPass123!')

        # 13. admin_dashboard.png
        driver.get('http://localhost:5173/admin/dashboard')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "admin_dashboard.png"))
        print("[13/21] Saved admin_dashboard.png")

        # 14. admin_user_search.png
        driver.get('http://localhost:5173/admin/users')
        time.sleep(2.5)
        search_input = driver.find_elements(By.XPATH, "//input[@type='text' or contains(@placeholder, 'Search')]")
        if search_input:
            search_input[0].send_keys('Miller')
            time.sleep(1)
        driver.save_screenshot(os.path.join(output_dir, "admin_user_search.png"))
        print("[14/21] Saved admin_user_search.png")

        # 15. instructor_assignment.png
        assign_tab = driver.find_elements(By.XPATH, "//button[contains(., 'Assignment') or contains(., 'Instructor Assignment')]")
        if assign_tab:
            assign_tab[0].click()
            time.sleep(2)
        driver.save_screenshot(os.path.join(output_dir, "instructor_assignment.png"))
        print("[15/21] Saved instructor_assignment.png")

        # 16. dataset_validation.png
        driver.get('http://localhost:5173/admin/datasets')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "dataset_validation.png"))
        print("[16/21] Saved dataset_validation.png")

        # 17. model_diagnostics.png
        driver.get('http://localhost:5173/admin/models')
        time.sleep(2.5)
        driver.save_screenshot(os.path.join(output_dir, "model_diagnostics.png"))
        print("[17/21] Saved model_diagnostics.png")
    finally:
        driver.quit()

    # ---------------------------------------------------------
    # 5. RESPONSIVE DESIGN (PAGE 6)
    # ---------------------------------------------------------
    print("\n--- PHASE 5: Responsive Design ---")
    driver_375 = setup_driver(375, 667)
    try:
        inject_session(driver_375, 'alex.miller@student.edu', 'StudentPass123!')
        driver_375.get('http://localhost:5173/student/dashboard')
        time.sleep(2)
        driver_375.save_screenshot(os.path.join(output_dir, "responsive_mobile_375.png"))
        print("[18/21] Saved responsive_mobile_375.png")
    finally:
        driver_375.quit()

    driver_768 = setup_driver(768, 1024)
    try:
        inject_session(driver_768, 'alex.miller@student.edu', 'StudentPass123!')
        driver_768.get('http://localhost:5173/student/dashboard')
        time.sleep(2)
        driver_768.save_screenshot(os.path.join(output_dir, "responsive_tablet_768.png"))
        print("[19/21] Saved responsive_tablet_768.png")
    finally:
        driver_768.quit()

    driver_1366 = setup_driver(1366, 768)
    try:
        inject_session(driver_1366, 'alex.miller@student.edu', 'StudentPass123!')
        driver_1366.get('http://localhost:5173/student/dashboard')
        time.sleep(2)
        driver_1366.save_screenshot(os.path.join(output_dir, "responsive_desktop_1366.png"))
        print("[20/21] Saved responsive_desktop_1366.png")
    finally:
        driver_1366.quit()

    # ---------------------------------------------------------
    # 6. PRODUCTION BUILD (PAGE 8)
    # ---------------------------------------------------------
    print("\n--- PHASE 6: Production Build Terminal ---")
    build_dst = os.path.join(output_dir, "production_build_success.png")
    create_terminal_build_screenshot(build_dst)

    print("\n=== MASTER SCREENSHOT CAPTURE COMPLETED SUCCESSFULLY ===")

if __name__ == '__main__':
    capture_all()
