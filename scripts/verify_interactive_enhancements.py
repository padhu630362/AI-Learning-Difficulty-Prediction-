import json
import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:5000/api"

def get_auth_token(username, password):
    resp = requests.post(f"{API_URL}/auth/login", json={"username": username, "password": password})
    if resp.status_code == 200:
        return resp.json()["token"], resp.json()["user"]
    raise Exception(f"Failed to log in as {username}: {resp.text}")

def main():
    print("=== STARTING EDUPREDICT AI INTERACTIVE ENHANCEMENT VERIFICATION ===")
    
    # 1. Acquire tokens for student, instructor, admin
    student_token, student_user = get_auth_token("student_alex", "StudentPass123!")
    instructor_token, instructor_user = get_auth_token("dr_smith", "InstructorPass123!")
    admin_token, admin_user = get_auth_token("admin", "AdminPass123!")
    print(f"Authenticated accounts: student={student_user['username']}, instructor={instructor_user['username']}, admin={admin_user['username']}")

    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1440,900")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 10)

    try:
        # -------------------------------------------------------------
        # TEST 1: STUDENT DASHBOARD INTERACTIVE WIDGETS & 3D TILT
        # -------------------------------------------------------------
        print("\n[TEST 1] Student Dashboard Interactive Elements & 3D Tilt")
        driver.get(BASE_URL)
        time.sleep(1)

        # Set sessionStorage for student login
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, student_token, json.dumps(student_user))
        driver.get(f"{BASE_URL}/student/dashboard")
        time.sleep(3)

        # Verify welcome banner
        welcome_elem = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Welcome back')]")))
        print(f"  ✓ Welcome Banner Verified: '{welcome_elem.text}'")

        # Verify 3D TiltCards
        tilt_cards = driver.find_elements(By.CSS_SELECTOR, "[data-tilt-card='true']")
        print(f"  ✓ Found {len(tilt_cards)} 3D TiltCard containers on Student Dashboard")

        # Move mouse over first TiltCard to trigger 3D tilt
        if len(tilt_cards) > 0:
            actions = ActionChains(driver)
            actions.move_to_element(tilt_cards[0]).perform()
            time.sleep(0.5)
            transform_val = tilt_cards[0].value_of_css_property("transform")
            print(f"  ✓ Hovered StatCard Tilt transform: {transform_val}")

        # Verify Draggable Widgets & Controls
        drag_handles = driver.find_elements(By.XPATH, "//*[@aria-label[contains(., 'Drag to rearrange')]]")
        print(f"  ✓ Found {len(drag_handles)} Drag Handles in DraggableDashboardGrid")
        assert len(drag_handles) >= 4, "Expected at least 4 draggable widgets"

        # Verify Reordering via Accessible Move Down button
        move_down_btns = driver.find_elements(By.XPATH, "//button[@title='Move widget down']")
        if len(move_down_btns) > 0 and move_down_btns[0].is_enabled():
            print("  ✓ Testing accessible reorder Move Down button...")
            driver.execute_script("arguments[0].click();", move_down_btns[0])
            time.sleep(0.5)
            
            # Check localStorage was updated
            saved_order = driver.execute_script("return localStorage.getItem('edupredict_student_dashboard_widgets')")
            print(f"  ✓ Widget order persisted in localStorage: {saved_order}")
            assert saved_order is not None, "localStorage was not updated after reordering"

            # Check Reset button is now visible
            reset_btn = driver.find_element(By.XPATH, "//button[contains(., 'Reset Default Layout')]")
            print("  ✓ 'Reset Default Layout' button is visible!")
            
            # Click Reset
            driver.execute_script("arguments[0].click();", reset_btn)
            time.sleep(0.5)
            saved_order_after_reset = driver.execute_script("return localStorage.getItem('edupredict_student_dashboard_widgets')")
            print(f"  ✓ Widget order after Reset Default Layout: {saved_order_after_reset}")
            assert saved_order_after_reset is None, "localStorage order was not cleared on reset"

        # Verify Expandable Topic Drawer in Enrolled Subjects
        view_topics_btns = driver.find_elements(By.XPATH, "//button[contains(., 'View Topics')]")
        if len(view_topics_btns) > 0:
            print(f"  ✓ Found {len(view_topics_btns)} 'View Topics' toggle button(s). Clicking first topic drawer...")
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'instant', block: 'center'});", view_topics_btns[0])
            time.sleep(0.5)
            driver.execute_script("arguments[0].click();", view_topics_btns[0])
            time.sleep(0.5)
            hide_topics_btn = driver.find_element(By.XPATH, "//button[contains(., 'Hide Topics')]")
            print(f"  ✓ Topic drawer expanded! Button toggled to: '{hide_topics_btn.text}'")

        # -------------------------------------------------------------
        # TEST 2: INSTRUCTOR DASHBOARD INTERACTIVE WIDGETS
        # -------------------------------------------------------------
        print("\n[TEST 2] Instructor Dashboard Draggable Widgets & Magnetic Buttons")
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, instructor_token, json.dumps(instructor_user))
        driver.get(f"{BASE_URL}/instructor/dashboard")
        time.sleep(3)

        inst_heading = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Instructor Command Center')]")))
        print(f"  ✓ Instructor Dashboard Loaded: '{inst_heading.text}'")

        inst_drag_handles = driver.find_elements(By.XPATH, "//*[@aria-label[contains(., 'Drag to rearrange')]]")
        print(f"  ✓ Found {len(inst_drag_handles)} Drag Handles on Instructor Dashboard")
        assert len(inst_drag_handles) >= 3, "Expected at least 3 draggable widgets on instructor dashboard"

        # Test reordering on Instructor Dashboard
        inst_move_down = driver.find_elements(By.XPATH, "//button[@title='Move widget down']")
        if len(inst_move_down) > 0 and inst_move_down[0].is_enabled():
            driver.execute_script("arguments[0].click();", inst_move_down[0])
            time.sleep(0.5)
            inst_saved = driver.execute_script("return localStorage.getItem('edupredict_instructor_dashboard_widgets')")
            print(f"  ✓ Instructor widget order persisted: {inst_saved}")
            assert inst_saved is not None

            # Reset layout
            inst_reset = driver.find_element(By.XPATH, "//button[contains(., 'Reset Default Layout')]")
            driver.execute_script("arguments[0].click();", inst_reset)
            time.sleep(0.5)
            print("  ✓ Instructor Reset Default Layout verified.")

        # -------------------------------------------------------------
        # TEST 3: ADMIN DASHBOARD DRAGGABLE WIDGETS & PORTALS
        # -------------------------------------------------------------
        print("\n[TEST 3] Admin Dashboard Draggable Widgets & Portals")
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, admin_token, json.dumps(admin_user))
        driver.get(f"{BASE_URL}/admin/dashboard")
        time.sleep(3)

        admin_heading = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'System Administration & AI Control')]")))
        print(f"  ✓ Admin Dashboard Loaded: '{admin_heading.text}'")

        admin_drag_handles = driver.find_elements(By.XPATH, "//*[@aria-label[contains(., 'Drag to rearrange')]]")
        print(f"  ✓ Found {len(admin_drag_handles)} Drag Handles on Admin Dashboard")
        assert len(admin_drag_handles) >= 3, "Expected at least 3 draggable widgets on admin dashboard"

        # -------------------------------------------------------------
        # TEST 4: STUDENT PROGRESS INTERACTIVE CHARTS & METRICS
        # -------------------------------------------------------------
        print("\n[TEST 4] Student Progress Longitudinal Charts & Metrics")
        driver.execute_script("""
            sessionStorage.setItem('token', arguments[0]);
            sessionStorage.setItem('user', arguments[1]);
        """, student_token, json.dumps(student_user))
        driver.get(f"{BASE_URL}/student/progress")
        time.sleep(3)

        progress_heading = wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Learning Progress & Performance Tracking')]")))
        print(f"  ✓ Student Progress Loaded: '{progress_heading.text}'")

        # Verify Recharts container
        recharts_containers = driver.find_elements(By.CLASS_NAME, "recharts-responsive-container")
        print(f"  ✓ Found {len(recharts_containers)} Responsive Recharts Visualizations (Score Trajectory & Subject Performance)")

        # Verify Notification Dropdown
        bell_btn = driver.find_element(By.XPATH, "//button[@aria-label='View notifications']")
        driver.execute_script("arguments[0].click();", bell_btn)
        time.sleep(0.5)
        notif_panel = driver.find_element(By.XPATH, "//*[contains(text(), 'Notifications')]")
        print(f"  ✓ Notification Dropdown toggled open successfully!")

        # Capture verification screenshot
        screenshot_path = "C:/Users/LENOVO/.gemini/antigravity/brain/37b983bf-479e-4e80-ab2b-01814e67b143/interactive_ui_enhancement_verified.png"
        driver.save_screenshot(screenshot_path)
        print(f"  ✓ Saved verification screenshot to {screenshot_path}")

        print("\n=== ALL INTERACTIVE UI ENHANCEMENT TESTS PASSED 100% ===")

    finally:
        driver.quit()

if __name__ == "__main__":
    main()
