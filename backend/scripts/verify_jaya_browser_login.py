import os
import sys
import time
import shutil
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

opts = Options()
opts.add_argument('--headless=new')
opts.add_argument('--window-size=1366,768')
opts.add_argument('--no-sandbox')
opts.add_argument('--disable-dev-shm-usage')

driver = webdriver.Chrome(options=opts)
os.makedirs('reports', exist_ok=True)
artifact_dir = r"C:\Users\LENOVO\.gemini\antigravity\brain\37b983bf-479e-4e80-ab2b-01814e67b143"

try:
    print("\n--- Testing Jaya Instructor Login in Browser ---")
    driver.get('http://localhost:5173/login')
    wait = WebDriverWait(driver, 10)

    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys('s.v.jayabharathi1979@gmail.com')
    pwd_input.clear()
    pwd_input.send_keys('InstructorPass2026!')
    submit_btn.click()

    print("Submitting login form for Jaya...")
    wait.until(EC.url_contains('/instructor/dashboard'))
    print("SUCCESS! Browser redirected to:", driver.current_url)

    time.sleep(3)
    dash_screenshot = 'reports/demo_jaya_instructor_login_success.png'
    driver.save_screenshot(dash_screenshot)
    print(f"Instructor Dashboard screenshot saved: {dash_screenshot}")

    artifact_img = os.path.join(artifact_dir, 'jaya_instructor_login_verified.png')
    shutil.copyfile(dash_screenshot, artifact_img)
    print(f"Artifact screenshot updated: {artifact_img}")

    body_text = driver.find_element(By.TAG_NAME, 'body').text
    print("\nDashboard header/content excerpt:\n", body_text[:300])

    print("\nALL INSTRUCTOR BROWSER TESTS PASSED!")

except Exception as exc:
    print("Browser test failed:", exc)
    driver.save_screenshot('reports/jaya_login_debug_error.png')
    sys.exit(1)
finally:
    driver.quit()

