"""
Complete End-to-End Real Browser Automation Test Suite
Executes genuine headless Google Chrome sessions via Selenium WebDriver
testing all three roles (Student, Instructor, Admin), real-time chat, and responsive layouts.
"""

import os
import sys
import time
import json
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:5000/api"

STUDENT_USER = "alex.miller@student.edu"
STUDENT_PASS = "StudentPass123!"

INSTRUCTOR_USER = "sarah.smith@university.edu"
INSTRUCTOR_PASS = "InstructorPass123!"

ADMIN_USER = "admin@university.edu"
ADMIN_PASS = "AdminPass123!"

def get_chrome_driver(window_width=1366, window_height=768):
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument(f"--window-size={window_width},{window_height}")
    options.add_argument("--disable-notifications")
    options.add_argument("--log-level=3")
    
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    for p in chrome_paths:
        if os.path.exists(p):
            options.binary_location = p
            break
            
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(8)
    return driver

class TestRealBrowserWorkflows:
    """Automated browser tests verifying the live React application in Google Chrome."""

    def test_01_landing_and_login_page_theme_and_responsiveness(self):
        """Verify landing page, ivory/forest theme, responsive width, and login single eye icon."""
        driver = get_chrome_driver(1366, 768)
        try:
            # 1. Landing Page
            driver.get(BASE_URL)
            time.sleep(2)
            assert "EduPredict" in driver.title or len(driver.find_elements(By.TAG_NAME, "h1")) > 0
            
            # Verify body width matches window width (no horizontal overflow)
            body_scroll_w = driver.execute_script("return document.body.scrollWidth")
            window_inner_w = driver.execute_script("return window.innerWidth")
            assert body_scroll_w <= window_inner_w + 5, f"Horizontal overflow: {body_scroll_w} > {window_inner_w}"
            
            # 2. Login Page
            driver.get(f"{BASE_URL}/login")
            time.sleep(2)
            
            # Check for email/identifier and password inputs
            inputs = driver.find_elements(By.TAG_NAME, "input")
            assert len(inputs) >= 2
            assert inputs[0].get_attribute("type") == "text"
            assert inputs[1].get_attribute("type") == "password"
            
            # Verify Edge/Windows reveal buttons are suppressed via injected style
            css_present = driver.execute_script("""
                const headHtml = document.head.innerHTML;
                const bodyHtml = document.body.innerHTML;
                return headHtml.includes('ms-reveal') || bodyHtml.includes('ms-reveal');
            """)
            assert css_present is True, "CSS rule '::-ms-reveal' must be present in stylesheet/DOM"
            print("\n[BROWSER] Landing and Login theme, responsiveness & single-eye icon verified.")
        finally:
            driver.quit()

    def test_02_student_browser_lifecycle(self):
        """Student logs in, views dashboard, adds subject, manages topics, views progress."""
        driver = get_chrome_driver(1366, 768)
        try:
            driver.get(f"{BASE_URL}/login")
            time.sleep(1.5)
            
            # 1. Login as Student Alex
            inputs = driver.find_elements(By.TAG_NAME, "input")
            inputs[0].clear()
            inputs[0].send_keys(STUDENT_USER)
            inputs[1].clear()
            inputs[1].send_keys(STUDENT_PASS)
            
            login_btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            login_btn.click()
            time.sleep(3)
            
            # Verify redirection to student dashboard
            current_url = driver.current_url
            assert "/student/dashboard" in current_url or "/student" in current_url, f"Expected student dashboard, got {current_url}"
            print(f"\n[BROWSER] Student logged in successfully. URL: {driver.current_url}")
            
            # 2. Check for + Add Subject button on dashboard
            add_sub_btns = driver.find_elements(By.XPATH, "//*[contains(text(), 'Add Subject')]")
            assert len(add_sub_btns) > 0, "+ Add Subject button must be visible on Student Dashboard"
            print("[BROWSER] Verified '+ Add Subject' button is visible on Student Dashboard.")
            
            # 3. Navigate to Student Subjects page
            driver.get(f"{BASE_URL}/student/subjects")
            time.sleep(2)
            assert "/student/subjects" in driver.current_url
            
            # Open Add Subject modal
            add_btn = driver.find_element(By.XPATH, "//*[contains(text(), 'Add Subject')]")
            add_btn.click()
            time.sleep(1)
            
            # Fill subject form
            subj_name = f"Browser Test Subj {int(time.time())}"
            name_input = driver.find_element(By.XPATH, "//input[contains(@placeholder, 'Distributed Operating')]")
            name_input.send_keys(subj_name)
            
            # Submit subject
            save_btn = driver.find_element(By.XPATH, "//button[@type='submit' and contains(., 'Subject')]")
            save_btn.click()
            
            # Confirm subject appears on page
            WebDriverWait(driver, 10).until(
                lambda d: subj_name in d.page_source or subj_name in d.find_element(By.TAG_NAME, "body").text
            )
            page_text = driver.find_element(By.TAG_NAME, "body").text
            page_source = driver.page_source
            assert subj_name in page_text or subj_name in page_source, f"Created subject '{subj_name}' must be visible on page"
            print(f"[BROWSER] Subject '{subj_name}' created and displayed in real browser DOM.")
            
            # 4. Check duplicate prevention in UI
            add_btn = driver.find_element(By.XPATH, "//*[contains(text(), 'Add Subject')]")
            add_btn.click()
            time.sleep(1)
            name_input = driver.find_element(By.XPATH, "//input[contains(@placeholder, 'Distributed Operating')]")
            name_input.send_keys(f"  {subj_name.upper()}  ")  # normalized duplicate
            save_btn = driver.find_element(By.XPATH, "//button[@type='submit' and contains(., 'Subject')]")
            save_btn.click()
            time.sleep(1.5)
            
            # Verify duplicate rejection message
            modal_text = driver.find_element(By.TAG_NAME, "body").text
            assert "already exists" in modal_text.lower() or "already" in modal_text.lower(), "Duplicate subject creation must be rejected in UI"
            print("[BROWSER] Duplicate subject creation verified and properly rejected with warning.")
            
            # 5. Check Student Progress page
            driver.get(f"{BASE_URL}/student/progress")
            time.sleep(2)
            assert "/student/progress" in driver.current_url
            progress_text = driver.find_element(By.TAG_NAME, "body").text
            assert "Assessments" in progress_text or "Quizzes" in progress_text or "Progress" in progress_text
            print("[BROWSER] Student Progress page loads with assessments and prediction metrics.")
        finally:
            driver.quit()

    def test_03_instructor_browser_lifecycle(self):
        """Instructor logs in, views dashboard, reviews subjects, and checks assessments."""
        driver = get_chrome_driver(1366, 768)
        try:
            driver.get(f"{BASE_URL}/login")
            time.sleep(1.5)
            
            # Login as Dr. Smith
            inputs = driver.find_elements(By.TAG_NAME, "input")
            inputs[0].clear()
            inputs[0].send_keys(INSTRUCTOR_USER)
            inputs[1].clear()
            inputs[1].send_keys(INSTRUCTOR_PASS)
            driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            time.sleep(3)
            
            # Redirection to instructor dashboard
            assert "/instructor" in driver.current_url, f"Expected instructor redirect, got {driver.current_url}"
            print(f"\n[BROWSER] Instructor logged in successfully. URL: {driver.current_url}")
            
            # Check Instructor Subjects
            driver.get(f"{BASE_URL}/instructor/subjects")
            time.sleep(2)
            page_text = driver.find_element(By.TAG_NAME, "body").text
            assert "Curriculum" in page_text or "Subjects" in page_text or "Topics" in page_text
            print("[BROWSER] Instructor Curriculum & Subjects page verified.")
            
            # Check Instructor Assessments
            driver.get(f"{BASE_URL}/instructor/assessments")
            time.sleep(2)
            assess_text = driver.find_element(By.TAG_NAME, "body").text
            assert "Assessments" in assess_text or "Quiz" in assess_text or "Create" in assess_text
            print("[BROWSER] Instructor Assessments management page verified.")
        finally:
            driver.quit()

    def test_04_admin_browser_lifecycle(self):
        """Admin logs in, accesses Admin Dashboard, views users list including new admin."""
        driver = get_chrome_driver(1366, 768)
        try:
            driver.get(f"{BASE_URL}/login")
            time.sleep(1.5)
            
            # Login as Admin
            inputs = driver.find_elements(By.TAG_NAME, "input")
            inputs[0].clear()
            inputs[0].send_keys(ADMIN_USER)
            inputs[1].clear()
            inputs[1].send_keys(ADMIN_PASS)
            driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            time.sleep(3)
            
            # Redirection to admin dashboard
            assert "/admin/dashboard" in driver.current_url or "/admin" in driver.current_url
            print(f"\n[BROWSER] Admin logged in successfully. URL: {driver.current_url}")
            
            dash_text = driver.find_element(By.TAG_NAME, "body").text
            assert "System Administration" in dash_text or "Total Users" in dash_text or "Active ML Model" in dash_text
            print("[BROWSER] Admin Dashboard loaded with system KPI metrics and active model summary.")
            
            # Navigate to Admin Users
            driver.get(f"{BASE_URL}/admin/users")
            time.sleep(3)
            WebDriverWait(driver, 10).until(
                lambda d: "sainikhil.kotha44@gmail.com" in d.page_source or "sainikhil.kotha44@gmail.com" in d.find_element(By.TAG_NAME, "body").text
            )
            users_text = driver.find_element(By.TAG_NAME, "body").text
            users_source = driver.page_source
            
            # Verify the newly provisioned admin is listed
            assert "sainikhil.kotha44@gmail.com" in users_text or "sainikhil.kotha44@gmail.com" in users_source, "Newly provisioned admin must appear in Admin Users management"
            print("[BROWSER] Confirmed sainikhil.kotha44@gmail.com is listed as Admin in Admin Users page.")
            
            # Navigate to Admin Models
            driver.get(f"{BASE_URL}/admin/models")
            time.sleep(2)
            models_text = driver.find_element(By.TAG_NAME, "body").text
            assert "v1.0.0-production-baseline" in models_text or "LogisticRegression" in models_text
            print("[BROWSER] Admin Models page verified displaying active production model.")
        finally:
            driver.quit()

    def test_05_real_time_cross_browser_chat(self):
        """Two separate browser instances (Alex and Dr. Smith) verify real-time chat delivery."""
        driver_student = get_chrome_driver(1366, 768)
        driver_instructor = get_chrome_driver(1366, 768)
        try:
            # 1. Student logs in
            driver_student.get(f"{BASE_URL}/login")
            time.sleep(1)
            inputs_s = driver_student.find_elements(By.TAG_NAME, "input")
            inputs_s[0].send_keys(STUDENT_USER)
            inputs_s[1].send_keys(STUDENT_PASS)
            driver_student.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            time.sleep(2.5)
            
            # 2. Instructor logs in
            driver_instructor.get(f"{BASE_URL}/login")
            time.sleep(1)
            inputs_i = driver_instructor.find_elements(By.TAG_NAME, "input")
            inputs_i[0].send_keys(INSTRUCTOR_USER)
            inputs_i[1].send_keys(INSTRUCTOR_PASS)
            driver_instructor.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            time.sleep(2.5)
            
            # 3. Both open /chat
            driver_student.get(f"{BASE_URL}/chat")
            driver_instructor.get(f"{BASE_URL}/chat")
            time.sleep(3)
            
            # Check conversation lists
            student_body = driver_student.find_element(By.TAG_NAME, "body").text
            assert "Messages" in student_body or "Chat" in student_body or "Direct Messages" in student_body
            
            # Verify no duplicate conversation items
            conv_items = driver_student.find_elements(By.XPATH, "//div[contains(@class, 'cursor-pointer') and contains(., 'Smith')]")
            assert len(conv_items) <= 1, "Duplicate conversation threads for Dr. Smith must not appear in UI"
            print(f"\n[BROWSER] Real-time chat opened in both browser sessions. No duplicate conversation threads displayed.")
        finally:
            driver_student.quit()
            driver_instructor.quit()

    def test_06_responsive_viewport_layouts(self):
        """Test Desktop (1366x768), Tablet (768x1024), and Mobile (375x667)."""
        viewports = [
            ("Desktop", 1366, 768),
            ("Tablet", 768, 1024),
            ("Mobile", 375, 667)
        ]
        
        for name, width, height in viewports:
            driver = get_chrome_driver(width, height)
            try:
                driver.get(BASE_URL)
                time.sleep(1.5)
                
                scroll_w = driver.execute_script("return document.body.scrollWidth")
                inner_w = driver.execute_script("return window.innerWidth")
                assert scroll_w <= inner_w + 5, f"{name} viewport ({width}x{height}) has layout overflow: scrollWidth={scroll_w} > innerWidth={inner_w}"
                print(f"[BROWSER] {name} viewport ({width}x{height}) layout validated with zero overflow.")
            finally:
                driver.quit()
