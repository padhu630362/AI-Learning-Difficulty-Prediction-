import os
import sys
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

opts = Options()
opts.add_argument('--headless=new')
opts.add_argument('--window-size=1280,800')
opts.add_argument('--no-sandbox')
opts.add_argument('--disable-dev-shm-usage')

driver = webdriver.Chrome(options=opts)

try:
    print('Navigating to http://localhost:5173/login ...')
    driver.get('http://localhost:5173/login')

    wait = WebDriverWait(driver, 10)
    ident_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd_input = driver.find_element(By.XPATH, '//input[@type="password"]')
    submit_btn = driver.find_element(By.XPATH, '//button[@type="submit"]')

    print('Filling credentials for student: s_v_padmavathi2005 ...')
    ident_input.clear()
    ident_input.send_keys('s_v_padmavathi2005')

    pwd_input.clear()
    pwd_input.send_keys('StudentPass123!')

    print('Clicking submit button ...')
    submit_btn.click()

    wait.until(EC.url_contains('/student/dashboard'))
    print('SUCCESS! Redirected to:', driver.current_url)

    time.sleep(2)
    body_text = driver.find_element(By.TAG_NAME, 'body').text
    print('Dashboard body excerpt:\n', body_text[:200])

    os.makedirs('reports', exist_ok=True)
    driver.save_screenshot('reports/actual_student_login_verified.png')
    print('Screenshot saved to reports/actual_student_login_verified.png')

except Exception as e:
    print('Test failed with error:', e)
    driver.save_screenshot('reports/login_failure_debug.png')
    sys.exit(1)
finally:
    driver.quit()

