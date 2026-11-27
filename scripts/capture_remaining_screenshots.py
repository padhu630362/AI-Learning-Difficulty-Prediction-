import os
import sys
import time
import json
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

output_dir = os.path.abspath("frontend/report/screenshots")
os.makedirs(output_dir, exist_ok=True)

def setup_driver(w=1366, h=850):
    opts = Options()
    opts.add_argument('--headless=new')
    opts.add_argument(f'--window-size={w},{h}')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--disable-gpu')
    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(6)
    return driver

def inject_session_real(driver, username, password):
    resp = requests.post('http://127.0.0.1:5000/api/auth/login', json={
        'username': username,
        'password': password
    })
    data = resp.json()
    token = data['token']
    ref_tok = data.get('refresh_token', '')
    user_json = json.dumps(data['user'])
    sess_id = data.get('session_id', '')

    driver.get('http://127.0.0.1:5173/')
    time.sleep(1)
    driver.execute_script(f"""
        sessionStorage.setItem('token', '{token}');
        sessionStorage.setItem('refresh_token', '{ref_tok}');
        sessionStorage.setItem('user', JSON.stringify({user_json}));
        sessionStorage.setItem('session_id', '{sess_id}');
    """)
    return data['user']

def capture_all_targets():
    print("=== CAPTURING TARGETED SCREENSHOTS WITH REAL LOGIN SESSIONS ===")

    # -------------------------------------------------------------
    # 1. INSTRUCTOR WORKFLOWS (9, 11, 12)
    # -------------------------------------------------------------
    driver = setup_driver(1366, 850)
    try:
        inject_session_real(driver, 'sarah.smith@university.edu', 'InstructorPass123!')

        # 9. assessment_question_authoring.png
        driver.get('http://127.0.0.1:5173/instructor/assessments')
        time.sleep(2.5)
        print("Instructor Assessments URL:", driver.current_url)

        new_btns = driver.find_elements(By.XPATH, "//button[contains(., 'New Assessment')]")
        if new_btns:
            new_btns[0].click()
            time.sleep(1.5)
            # Add coding problem
            prog_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Programming')]")
            if prog_btns:
                driver.execute_script("arguments[0].scrollIntoView(true);", prog_btns[0])
                time.sleep(0.5)
                prog_btns[0].click()
                time.sleep(1)
            driver.save_screenshot(os.path.join(output_dir, "assessment_question_authoring.png"))
            print("[9] Saved assessment_question_authoring.png")
            # Close modal
            cancel_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Cancel') or contains(., 'Close')]")
            if cancel_btns:
                cancel_btns[0].click()
                time.sleep(0.5)

        # 11. learning_material_upload.png
        driver.get('http://127.0.0.1:5173/instructor/subjects')
        time.sleep(2.5)
        mat_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Materials & Notes') or contains(., 'Materials')]")
        if mat_btns:
            driver.execute_script("arguments[0].scrollIntoView(true);", mat_btns[0])
            time.sleep(0.5)
            mat_btns[0].click()
            time.sleep(2)
            driver.save_screenshot(os.path.join(output_dir, "learning_material_upload.png"))
            print("[11] Saved learning_material_upload.png")
            close_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Close')]")
            if close_btns:
                close_btns[0].click()
                time.sleep(0.5)

        # 12. instructor_submission_grading.png
        driver.get('http://127.0.0.1:5173/instructor/assessments')
        time.sleep(2.5)
        subm_btns = driver.find_elements(By.XPATH, "//button[contains(., 'submitted') or contains(., 'Submissions') or contains(., 'Review')]")
        if subm_btns:
            subm_btns[0].click()
            time.sleep(2)
            driver.save_screenshot(os.path.join(output_dir, "instructor_submission_grading.png"))
            print("[12] Saved instructor_submission_grading.png")
    finally:
        driver.quit()

    # -------------------------------------------------------------
    # 2. STUDENT WORKFLOWS (5, 6, 7)
    # -------------------------------------------------------------
    driver = setup_driver(1366, 850)
    try:
        inject_session_real(driver, 'alex.miller@student.edu', 'StudentPass123!')
        driver.get('http://127.0.0.1:5173/student/subjects')
        time.sleep(2.5)
        print("Student Subjects URL:", driver.current_url)

        # Click Subject tab for CS101 Data Structures
        sub_tabs = driver.find_elements(By.XPATH, "//button[contains(., 'CS101') or contains(., 'Data Structures')]")
        if sub_tabs:
            sub_tabs[0].click()
            time.sleep(1.5)

        # Click AI Practice Quiz on Topic 1
        quiz_triggers = driver.find_elements(By.XPATH, "//button[contains(., 'AI Practice Quiz')]")
        if quiz_triggers:
            driver.execute_script("arguments[0].scrollIntoView(true);", quiz_triggers[0])
            time.sleep(0.5)
            quiz_triggers[0].click()
            time.sleep(1.5)

            # In modal, click Generate Practice Quiz
            gen_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Generate Practice Quiz')]")
            if gen_btns:
                gen_btns[0].click()
                print("Generating AI Practice Quiz via Gemini 3...")
                time.sleep(10)

                # Look for question number tabs or next button
                q_tabs = driver.find_elements(By.XPATH, "//button[contains(@class, 'rounded') and (text()='1' or text()='2' or text()='3')]")
                
                # Navigate to Q2 (Descriptive / Written answer)
                if len(q_tabs) >= 2:
                    q_tabs[1].click()
                    time.sleep(1)

                # Type into textarea
                textareas = driver.find_elements(By.TAG_NAME, 'textarea')
                if textareas:
                    textareas[0].clear()
                    textareas[0].send_keys(
                        "Contiguous memory allocation places array elements in adjacent physical memory locations. "
                        "Because each element occupies a constant word size, the memory address of element i is calculated as "
                        "Base_Address + (i * Element_Size), yielding deterministic O(1) random access. "
                        "In low-level languages like C, array bounds checking is omitted for speed, leading to buffer overflow risks, "
                        "whereas Java performs automated boundary validation at runtime, throwing ArrayIndexOutOfBoundsException."
                    )
                    time.sleep(0.5)
                driver.save_screenshot(os.path.join(output_dir, "written_answer_quiz.png"))
                print("[5] Saved written_answer_quiz.png")

                # Navigate to Q3 (Coding Question)
                if len(q_tabs) >= 3:
                    q_tabs[2].click()
                    time.sleep(1.5)

                # Run code
                run_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Run Code') or contains(., 'Execute')]")
                if run_btn:
                    driver.execute_script("arguments[0].scrollIntoView(true);", run_btn[0])
                    time.sleep(0.5)
                    run_btn[0].click()
                    print("Executing Python sandbox compiler...")
                    time.sleep(3.5)

                driver.save_screenshot(os.path.join(output_dir, "coding_quiz_execution.png"))
                print("[6] Saved coding_quiz_execution.png")

                # Submit quiz
                submit_btn = driver.find_elements(By.XPATH, "//button[contains(., 'Submit Practice Quiz')]")
                if submit_btn:
                    driver.execute_script("arguments[0].scrollIntoView(true);", submit_btn[0])
                    time.sleep(0.5)
                    submit_btn[0].click()
                    print("Submitting quiz for grading...")
                    time.sleep(3.5)

                driver.save_screenshot(os.path.join(output_dir, "student_quiz_results.png"))
                print("[7] Saved student_quiz_results.png")
    finally:
        driver.quit()

    print("\n=== TARGET SCREENSHOT CAPTURE PROCESS FINISHED ===")

if __name__ == '__main__':
    capture_all_targets()
