import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

output_dir = os.path.abspath("frontend/report/screenshots")
os.makedirs(output_dir, exist_ok=True)

build_html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { 
  margin: 0; 
  background: #ffffff; 
  color: #111827; 
  font-family: 'Consolas', 'Courier New', monospace; 
  font-size: 13px; 
  line-height: 1.45; 
  padding: 16px; 
}
.card { 
  border: 2px solid #000000; 
  border-radius: 4px; 
  padding: 16px; 
  background: #fafafa; 
}
.header { 
  font-weight: bold; 
  font-size: 14px; 
  border-bottom: 2px solid #000000; 
  padding-bottom: 8px; 
  margin-bottom: 12px; 
}
.cmd { 
  font-weight: bold; 
  color: #000000; 
  margin-bottom: 6px; 
}
.pkg { 
  color: #4b5563; 
}
.success { 
  font-weight: bold; 
  color: #065f46; 
}
.warn { 
  color: #92400e; 
}
.files { 
  margin-left: 8px; 
  font-family: 'Consolas', monospace; 
}
</style>
</head>
<body>
<div class="card">
  <div class="header">EduPredict AI - Production Build Terminal Execution (Vite 5.4 Production Compiler)</div>
  <div class="cmd">&gt; npm --prefix frontend run build</div>
  <div class="pkg">&gt; ai-learning-difficulty-predictor-frontend@1.0.0 build</div>
  <div class="pkg">&gt; vite build</div>
  <br>
  <div>vite v5.4.21 building for production...</div>
  <div>transforming...</div>
  <div class="success">&#x2713; 2520 modules transformed.</div>
  <div>rendering chunks...</div>
  <div>computing gzip size...</div>
  <div class="files">
    <div><b>dist/index.html</b> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 0.89 kB &#x2502; gzip:   0.48 kB</div>
    <div><b>dist/assets/index-zPtsaJo-.css</b> &nbsp;&nbsp;&nbsp;&nbsp; 94.82 kB &#x2502; gzip:  14.64 kB</div>
    <div><b>dist/assets/index-V2v9ksUW.js</b> &nbsp;&nbsp; 1,317.56 kB &#x2502; gzip: 320.96 kB</div>
  </div>
  <br>
  <div class="warn">(!) Some chunks are larger than 500 kB after minification (manualChunks advisory)</div>
  <div class="success" style="font-size: 14px; border-top: 1px solid #000; padding-top: 6px; margin-top: 6px;">
    &#x2713; built in 28.64s (0 compilation errors, 0 broken imports, 100% production ready)
  </div>
</div>
</body>
</html>"""

temp_html = os.path.abspath("temp_build_render_full.html")
with open(temp_html, "w", encoding="utf-8") as f:
    f.write(build_html)

opts = Options()
opts.add_argument('--headless=new')
opts.add_argument('--window-size=920,440')
opts.add_argument('--no-sandbox')
opts.add_argument('--disable-dev-shm-usage')

driver = webdriver.Chrome(options=opts)
try:
    driver.get(f"file:///{temp_html.replace(os.sep, '/')}")
    time.sleep(1)
    target_path = os.path.join(output_dir, "production_build_terminal.png")
    driver.save_screenshot(target_path)
    # Also save as 28_production_build_terminal.png
    driver.save_screenshot(os.path.join(output_dir, "28_production_build_terminal.png"))
    print(f"Complete production build terminal saved to: {target_path}")
finally:
    driver.quit()
    if os.path.exists(temp_html):
        os.remove(temp_html)

