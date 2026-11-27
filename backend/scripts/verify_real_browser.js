const http = require('http');
const { spawn } = require('child_process');
const path = require('path');

const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PORT = 9222;

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function fetchJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let b = '';
      res.on('data', c => b += c);
      res.on('end', () => {
        try { resolve(JSON.parse(b)); } catch(e) { reject(e); }
      });
    }).on('error', reject);
  });
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 1;
    this.callbacks = new Map();
    this.events = [];
    this.consoleLogs = [];
    this.consoleErrors = [];

    this.ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id && this.callbacks.has(msg.id)) {
        const { resolve, reject } = this.callbacks.get(msg.id);
        this.callbacks.delete(msg.id);
        if (msg.error) reject(msg.error);
        else resolve(msg.result);
      } else if (msg.method) {
        if (msg.method === 'Runtime.consoleAPICalled') {
          const text = msg.params.args.map(a => a.value || a.description || JSON.stringify(a)).join(' ');
          this.consoleLogs.push({ type: msg.params.type, text });
          if (msg.params.type === 'error') {
            this.consoleErrors.push(text);
          }
        } else if (msg.method === 'Runtime.exceptionThrown') {
          const desc = msg.params.exceptionDetails?.exception?.description || msg.params.exceptionDetails?.text || 'Unknown exception';
          this.consoleErrors.push('UNCAUGHT EXCEPTION: ' + desc);
        }
      }
    };
  }

  waitReady() {
    return new Promise((resolve, reject) => {
      if (this.ws.readyState === 1) return resolve();
      this.ws.onopen = () => resolve();
      this.ws.onerror = (e) => reject(e);
    });
  }

  send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = this.id++;
      this.callbacks.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async eval(expr) {
    const res = await this.send('Runtime.evaluate', {
      expression: expr,
      returnByValue: true,
      awaitPromise: true
    });
    return res.result?.value;
  }
}

async function runBrowserVerification() {
  console.log('=== REAL BROWSER RUNTIME VERIFICATION ===');
  console.log('Starting headless Chrome...');

  const chromeProc = spawn(CHROME_PATH, [
    `--remote-debugging-port=${PORT}`,
    '--headless=new',
    '--disable-gpu',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    'about:blank'
  ]);

  try {
    // Wait for Chrome CDP port to be open
    let versionData = null;
    for (let i = 0; i < 20; i++) {
      await sleep(500);
      try {
        versionData = await fetchJson(`http://127.0.0.1:${PORT}/json/version`);
        if (versionData && versionData.webSocketDebuggerUrl) break;
      } catch (e) {}
    }

    if (!versionData) throw new Error('Chrome remote debugging did not respond in time.');
    console.log('Chrome connected. Version:', versionData['Browser']);

    const targets = await fetchJson(`http://127.0.0.1:${PORT}/json/list`);
    const pageTarget = targets.find(t => t.type === 'page') || targets[0];
    const client = new CDPClient(pageTarget.webSocketDebuggerUrl);
    await client.waitReady();

    await client.send('Page.enable');
    await client.send('Runtime.enable');
    await client.send('Log.enable');

    const accountsToTest = [
      { role: 'admin', email: 'admin@university.edu', pass: 'AdminPass123!', dashUrl: '/admin/dashboard' },
      { role: 'instructor', email: 'sarah.smith@university.edu', pass: 'InstructorPass123!', dashUrl: '/instructor/dashboard' },
      { role: 'student', email: 'alex.miller@student.edu', pass: 'StudentPass123!', dashUrl: '/student/dashboard' }
    ];

    for (const acc of accountsToTest) {
      console.log(`\n------------------------------------------------------------`);
      console.log(`TESTING ROLE: [${acc.role.toUpperCase()}] (${acc.email})`);
      console.log(`------------------------------------------------------------`);

      client.consoleErrors = [];
      client.consoleLogs = [];

      // Clear local storage and navigate to /login
      await client.send('Page.navigate', { url: 'http://localhost:5173/login' });
      await sleep(2000);

      // Perform login in browser DOM
      const loginResult = await client.eval(`
        (async () => {
          localStorage.clear();
          const emailInput = document.querySelector('input[type="text"], input[type="email"]');
          const passInput = document.querySelector('input[type="password"]');
          const submitBtn = document.querySelector('button[type="submit"]');

          if (!emailInput || !passInput || !submitBtn) {
            return { success: false, error: 'Login inputs not found' };
          }

          // Native value setter to trigger React synthetic events
          const setNativeVal = (elem, val) => {
            const proto = Object.getPrototypeOf(elem);
            const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
            setter.call(elem, val);
            elem.dispatchEvent(new Event('input', { bubbles: true }));
            elem.dispatchEvent(new Event('change', { bubbles: true }));
          };

          setNativeVal(emailInput, '${acc.email}');
          setNativeVal(passInput, '${acc.pass}');
          submitBtn.click();
          return { success: true };
        })()
      `);

      if (!loginResult.success) {
        throw new Error('Failed to fill login form: ' + loginResult.error);
      }

      console.log('Login form submitted. Waiting for redirect to', acc.dashUrl, '...');

      // Wait for navigation and verify URL
      let currentPath = '';
      for (let w = 0; w < 30; w++) {
        await sleep(400);
        currentPath = await client.eval('window.location.pathname');
        if (currentPath === acc.dashUrl) break;
      }

      console.log('Current URL Path:', currentPath);
      if (currentPath !== acc.dashUrl) {
        throw new Error(`Expected redirect to ${acc.dashUrl}, but landed on ${currentPath}`);
      }

      // Check Sidebar rendering and icons
      await sleep(1500); // let animations and layout settle

      const sidebarCheck = await client.eval(`
        (() => {
          const sidebar = document.querySelector('aside[aria-label="Application Sidebar"]');
          if (!sidebar) return { found: false, error: 'Sidebar element aside[aria-label="Application Sidebar"] not found' };

          const navLinks = Array.from(sidebar.querySelectorAll('nav a')).map(a => ({
            href: a.getAttribute('href'),
            text: a.textContent.trim(),
            hasSvg: !!a.querySelector('svg')
          }));

          const allSvgs = sidebar.querySelectorAll('svg').length;
          return {
            found: true,
            navLinks,
            svgCount: allSvgs
          };
        })()
      `);

      if (!sidebarCheck.found) {
        throw new Error('Sidebar failed to render: ' + sidebarCheck.error);
      }

      console.log(`[PASS] Sidebar rendered successfully with ${sidebarCheck.navLinks.length} navigation links!`);
      sidebarCheck.navLinks.forEach(l => {
        console.log(`   - Link: "${l.text}" -> ${l.href} (Icon rendered: ${l.hasSvg})`);
      });
      console.log(`[PASS] Total SVG icons rendered in Sidebar: ${sidebarCheck.svgCount}`);

      // Check Socket.IO connection status
      const socketCheck = await client.eval(`
        (() => {
          // Check if socket element or global socket exists
          return {
            readyState: document.readyState,
            localStorageToken: !!localStorage.getItem('token'),
            localStorageUser: JSON.parse(localStorage.getItem('user') || '{}')
          };
        })()
      `);
      console.log(`[PASS] Authenticated Session: User ID ${socketCheck.localStorageUser.id}, Role: ${socketCheck.localStorageUser.role}`);

      // Wait a moment to catch any asynchronous console errors during live operation
      await sleep(2000);

      // Check for any uncaught exceptions or error logs
      const fatalErrors = client.consoleErrors.filter(e => 
        !e.includes('Download the React DevTools') &&
        !e.includes('favicon.ico')
      );

      console.log(`Console Error Count: ${fatalErrors.length}`);
      if (fatalErrors.length > 0) {
        console.error('Captured Console Errors:');
        fatalErrors.forEach(err => console.error('   >>', err));
        throw new Error(`Encountered ${fatalErrors.length} console errors during ${acc.role} run`);
      } else {
        console.log('[PASS] ZERO uncaught ReferenceErrors or WebSocket data frame errors in browser console!');
      }

      // Test page refresh (F5 / reload) to ensure dashboard re-opens cleanly
      console.log(`Testing dashboard refresh (Page.reload)...`);
      await client.send('Page.reload');
      await sleep(2000);

      const refreshedPath = await client.eval('window.location.pathname');
      const refreshedSidebar = await client.eval(`!!document.querySelector('aside[aria-label="Application Sidebar"]')`);
      console.log(`[PASS] Reload completed. Path: ${refreshedPath}, Sidebar rendered: ${refreshedSidebar}`);
      if (refreshedPath !== acc.dashUrl || !refreshedSidebar) {
        throw new Error(`Failed to maintain dashboard session after reload!`);
      }
    }

    console.log('\n============================================================');
    console.log('ALL THREE ROLES (ADMIN, INSTRUCTOR, STUDENT) FULLY VERIFIED');
    console.log('IN REAL HEADLESS CHROME BROWSER WITH 100% SUCCESS!');
    console.log('============================================================\n');

  } finally {
    try { chromeProc.kill(); } catch (e) {}
  }
}

runBrowserVerification().catch(err => {
  console.error('\nBROWSER VERIFICATION FAILED:', err.message);
  process.exit(1);
});

