import time
import os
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
    print("Navigating to http://localhost:5173/login ...")
    driver.get("http://localhost:5173/login")
    time.sleep(2)

    print("Current URL:", driver.current_url)
    print("Page Title:", driver.title)

    # Check console logs
    logs = driver.get_log('browser')
    severe = [l for l in logs if l.get('level') == 'SEVERE']
    print(f"Total console logs: {len(logs)} | SEVERE errors: {len(severe)}")
    for s in severe:
        print("  - SEVERE error:", s.get('message'))

    wait = WebDriverWait(driver, 5)
    ident = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="text"]')))
    pwd = driver.find_element(By.XPATH, '//input[@type="password"]')
    btn = driver.find_element(By.XPATH, '//button[@type="submit"]')
    print(f"Found login elements: Username input, Password input, Submit button ('{btn.text}')")

    screenshot_path = os.path.abspath("reports/login_page_live_verified.png")
    driver.save_screenshot(screenshot_path)
    print("Screenshot saved to:", screenshot_path)
finally:
    driver.quit()

