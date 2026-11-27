import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

opts = Options()
opts.add_argument('--headless=new')
opts.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
driver = webdriver.Chrome(options=opts)
try:
    driver.get('http://localhost:5173/login')
    time.sleep(2)
    inputs = driver.find_elements(By.TAG_NAME, 'input')
    print('Inputs count:', len(inputs))
    for i, inp in enumerate(inputs):
        print(f"Input {i}: type={inp.get_attribute('type')}, placeholder={inp.get_attribute('placeholder')}")

    # Enter credentials
    inputs[0].send_keys('alex@student.edupredict.com')
    inputs[1].send_keys('Student@123')
    
    # Check button text and click
    btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
    print('Submit button text:', btn.text)
    btn.click()
    time.sleep(3)

    print('Current URL after submit:', driver.current_url)
    print('Body text after submit:')
    print(driver.find_element(By.TAG_NAME, 'body').text)

    print('\n--- BROWSER CONSOLE LOGS ---')
    for entry in driver.get_log('browser'):
        print(entry)
finally:
    driver.quit()

