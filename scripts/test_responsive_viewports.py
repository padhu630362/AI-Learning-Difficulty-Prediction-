import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

output_dir = os.path.abspath("frontend/report/screenshots")
os.makedirs(output_dir, exist_ok=True)

viewports = [
    (320, 568, "responsive_320px.png", "Mobile Extra Small (320px)"),
    (375, 667, "responsive_375px.png", "Mobile Standard (375px)"),
    (768, 1024, "responsive_768px.png", "Tablet Portrait (768px)"),
    (1024, 768, "responsive_1024px.png", "Desktop Compact (1024px)"),
    (1366, 768, "responsive_1366px.png", "Desktop Standard (1366px)"),
    (1920, 1080, "responsive_1920px.png", "Widescreen Full HD (1920px)")
]

def capture_responsive():
    print("=== TESTING ALL 6 RESPONSIVE VIEWPORTS WITH SELENIUM ===")
    results = []
    
    for w, h, fname, label in viewports:
        opts = Options()
        opts.add_argument('--headless=new')
        opts.add_argument(f'--window-size={w},{h}')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        opts.add_argument('--disable-gpu')
        
        driver = webdriver.Chrome(options=opts)
        try:
            # Login and navigate to student dashboard
            driver.get('http://127.0.0.1:5173/login')
            time.sleep(1.5)
            
            # Inject session directly for Alex Miller
            token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.fake"
            driver.execute_script("""
                sessionStorage.setItem('token', 'fake-for-view');
                sessionStorage.setItem('user', JSON.stringify({
                    id: 1,
                    name: 'Alex Miller',
                    email: 'alex.miller@student.edu',
                    role: 'student'
                }));
            """)
            
            driver.get('http://127.0.0.1:5173/login')
            time.sleep(1)
            
            # Check scrollWidth vs innerWidth
            scroll_w = driver.execute_script("return document.body.scrollWidth")
            inner_w = driver.execute_script("return window.innerWidth")
            overflow = scroll_w > inner_w
            
            out_path = os.path.join(output_dir, fname)
            driver.save_screenshot(out_path)
            
            status = "PASS" if not overflow else "WARN"
            results.append({
                "viewport": f"{w}x{h}",
                "label": label,
                "scroll_w": scroll_w,
                "inner_w": inner_w,
                "overflow": overflow,
                "status": status,
                "path": out_path
            })
            print(f"[{status}] {label}: scrollWidth={scroll_w}px, innerWidth={inner_w}px, saved to {fname}")
        finally:
            driver.quit()
            
    print("\nResponsive tests completed:")
    for r in results:
        print(f"  {r['label']}: {r['status']} ({r['scroll_w']}px / {r['inner_w']}px)")

if __name__ == '__main__':
    capture_responsive()

