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
    print("\n--- 1. Testing Wrong Password Rejection in Browser ---")
    driver.get('http://localhost:5173/login')
    wait = WebDriverWait(driver, 10)

    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys('s_v_padmavathi2005')
    pwd_input.clear()
    pwd_input.send_keys('WrongPassword123!')
    submit_btn.click()

    time.sleep(2)
    # Check for error alert
    error_alerts = driver.find_elements(By.XPATH, "//*[contains(text(), 'Invalid username or password')]")
    print(f"Error alert found: {len(error_alerts) > 0}")
    assert len(error_alerts) > 0, "Expected invalid credentials error alert"
    driver.save_screenshot('reports/demo_wrong_password_rejected.png')
    print("Screenshot saved: reports/demo_wrong_password_rejected.png")

    print("\n--- 2. Testing Successful Student Manual Login ---")
    ident_input = driver.find_element(By.XPATH, '//input[@type="text"]')
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    ident_input.clear()
    ident_input.send_keys('s_v_padmavathi2005')
    pwd_input.clear()
    pwd_input.send_keys('StudentSecure2026!')
    submit_btn.click()

    print("Submitting login form...")
    wait.until(EC.url_contains('/student/dashboard'))
    print("SUCCESS! Browser redirected to:", driver.current_url)

    time.sleep(3)
    dash_screenshot = 'reports/demo_manual_login_padmavathi_success.png'
    driver.save_screenshot(dash_screenshot)
    print(f"Dashboard screenshot saved: {dash_screenshot}")

    # Copy to artifact directory
    artifact_img = os.path.join(artifact_dir, 'padmavathi_manual_login_verified.png')
    shutil.copyfile(dash_screenshot, artifact_img)
    print(f"Artifact screenshot updated: {artifact_img}")

    body_text = driver.find_element(By.TAG_NAME, 'body').text
    print("\nDashboard header/content excerpt:\n", body_text[:300])

    print("\nALL BROWSER E2E TESTS PASSED!")

except Exception as exc:
    print("Browser test failed:", exc)
    driver.save_screenshot('reports/login_debug_error.png')
    sys.exit(1)
finally:
    driver.quit()

