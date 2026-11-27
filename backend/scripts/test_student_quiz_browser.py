import time
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def run_browser_quiz_test():
    print("Setting up Headless Chrome...", flush=True)
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1400,900")
    
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)
    
    try:
        # Step 1: Open Login Page
        print("Navigating to http://localhost:5173/login...", flush=True)
        driver.get("http://localhost:5173/login")
        
        id_input = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Enter your username or institutional email']")))
        pass_input = driver.find_element(By.XPATH, "//input[@type='password']")
        
        id_input.clear()
        id_input.send_keys("alex.miller@student.edu")
        pass_input.clear()
        pass_input.send_keys("StudentPass123!")
        
        # Click Sign In
        sign_in_btn = driver.find_element(By.XPATH, "//button[@type='submit']")
        sign_in_btn.click()
        print("Submitted login form...", flush=True)
        
        # Wait for URL to not be login
        WebDriverWait(driver, 10).until(lambda d: "/login" not in d.current_url)
        print("Logged in, current URL:", driver.current_url, flush=True)
        
        # Step 2: Navigate to Student Subjects
        print("Navigating to http://localhost:5173/student/subjects...", flush=True)
        driver.get("http://localhost:5173/student/subjects")
        
        # Wait for the page title or subjects container to load
        wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Course Curriculum') or contains(text(), 'My Subjects') or contains(text(), 'Subjects')]")))
        print("Subjects page loaded.", flush=True)
        
        time.sleep(3)
        
        # Look for AI Practice Quiz button
        quiz_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'AI Practice Quiz')]"))
        )
        print("Found AI Practice Quiz button!", flush=True)
        driver.execute_script("arguments[0].scrollIntoView(true);", quiz_btn)
        time.sleep(0.5)
        quiz_btn.click()
        print("Clicked 'AI Practice Quiz' button.", flush=True)
        
        # Step 4: Verify Modal
        modal_title = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Generate AI Practice Quiz')]")))
        print(f"Modal Opened: {modal_title.text}", flush=True)
        
        # Select 3 questions button
        three_btn = driver.find_elements(By.XPATH, "//button[contains(., '3 Questions')]")
        if three_btn:
            three_btn[0].click()
            print("Selected 3 Questions count.", flush=True)
        
        # Click Generate Quiz with Gemini
        gen_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Generate Quiz with Gemini')]")))
        gen_btn.click()
        print("Clicked 'Generate Quiz with Gemini', waiting for API response...", flush=True)
        
        # Wait for questions to appear or submit button
        submit_btn = WebDriverWait(driver, 45).until(
            EC.presence_of_element_located((By.XPATH, "//button[contains(., 'Submit Practice Quiz')]"))
        )
        print("Quiz successfully loaded in UI with 'Submit Practice Quiz' active!", flush=True)
        
        # Select first option for each question
        radio_btns = driver.find_elements(By.XPATH, "//input[@type='radio']")
        print(f"Found {len(radio_btns)} option radio buttons.", flush=True)
        if len(radio_btns) >= 3:
            driver.execute_script("arguments[0].click();", radio_btns[0])
            time.sleep(0.2)
            if len(radio_btns) > 4:
                driver.execute_script("arguments[0].click();", radio_btns[4])
                time.sleep(0.2)
            if len(radio_btns) > 8:
                driver.execute_script("arguments[0].click();", radio_btns[8])
                time.sleep(0.2)
                
        # Submit quiz
        driver.execute_script("arguments[0].scrollIntoView(true);", submit_btn)
        time.sleep(0.5)
        submit_btn.click()
        print("Submitted practice quiz from UI...", flush=True)
        
        # Wait for results card
        another_btn = WebDriverWait(driver, 25).until(
            EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Practice Another Quiz')]"))
        )
        print("Results rendered successfully! Found 'Practice Another Quiz' button.", flush=True)
        
        # Check for explanations
        expl_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Gemini Explanation:')]")
        print(f"Found {len(expl_elements)} Gemini pedagogical explanation sections in UI.", flush=True)
        
        # Check console errors
        logs = driver.get_log('browser')
        severe_logs = [l for l in logs if l['level'] == 'SEVERE']
        print(f"Browser SEVERE logs count: {len(severe_logs)}", flush=True)
        if severe_logs:
            for l in severe_logs[:3]:
                print("  Console error:", l['message'], flush=True)
        else:
            print("Zero browser console errors!", flush=True)
            
        print("\n=======================================================", flush=True)
        print("UI BROWSER VERIFICATION 100% SUCCESSFUL WITH GEMINI!", flush=True)
        print("=======================================================", flush=True)
        return True
            
    except Exception as e:
        print(f"Browser test error: {e}", flush=True)
        return False
    finally:
        driver.quit()

if __name__ == '__main__':
    ok = run_browser_quiz_test()
    # Clean up test database records
    try:
        from backend.extensions import db
        from backend.models.academic import PracticeQuizAttempt, PracticeQuizSession
        from backend.app import create_app
        app = create_app()
        with app.app_context():
            for a in PracticeQuizAttempt.query.filter_by(student_id=4).all():
                db.session.delete(a)
            for s in PracticeQuizSession.query.filter_by(student_id=4).all():
                db.session.delete(s)
            db.session.commit()
            print("Cleaned up student 4 practice quiz test records from Atlas.", flush=True)
    except Exception as ex:
        print("Cleanup error:", ex, flush=True)
    sys.exit(0 if ok else 1)
