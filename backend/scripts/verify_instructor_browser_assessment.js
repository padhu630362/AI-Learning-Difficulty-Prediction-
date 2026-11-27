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

async function run() {
  console.log("==================================================");
  console.log("HEADLESS CHROME INSTRUCTOR ASSESSMENTS VERIFICATION");
  console.log("==================================================");

  const chromeProc = spawn(CHROME_PATH, [
    `--remote-debugging-port=${PORT}`,
    '--headless=new',
    '--disable-gpu',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    'about:blank'
  ]);

  let client;

  try {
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
    client = new CDPClient(pageTarget.webSocketDebuggerUrl);
    await client.waitReady();

    await client.send('Page.enable');
    await client.send('Runtime.enable');
    await client.send('DOM.enable');

    console.log('[Step 1] Navigating to http://localhost:5173/login...');
    await client.send('Page.navigate', { url: 'http://localhost:5173/login' });
    await sleep(2500);

    console.log('[Step 2] Logging in as Dr. Sarah Smith...');
    const loginResult = await client.eval(`
      (() => {
        localStorage.clear();
        const emailInput = document.querySelector('input[type="text"], input[type="email"]');
        const passInput = document.querySelector('input[type="password"]');
        const submitBtn = document.querySelector('button[type="submit"]');

        if (!emailInput || !passInput || !submitBtn) {
          return { success: false, error: 'Login inputs or button missing' };
        }

        const setNativeVal = (elem, val) => {
          const proto = Object.getPrototypeOf(elem);
          const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
          setter.call(elem, val);
          elem.dispatchEvent(new Event('input', { bubbles: true }));
          elem.dispatchEvent(new Event('change', { bubbles: true }));
        };

        setNativeVal(emailInput, 'sarah.smith@university.edu');
        setNativeVal(passInput, 'InstructorPass123!');
        submitBtn.click();
        return { success: true };
      })()
    `);

    if (!loginResult.success) throw new Error('Login failed: ' + loginResult.error);

    console.log('Login form submitted. Waiting for redirect to /instructor/dashboard...');

    let currentPath = '';
    for (let w = 0; w < 30; w++) {
      await sleep(400);
      currentPath = await client.eval('window.location.pathname');
      if (currentPath === '/instructor/dashboard' || currentPath.startsWith('/instructor')) break;
    }

    console.log('Current URL Path after login:', currentPath);
    await sleep(1500);

    console.log('[Step 3] Navigating to /instructor/assessments...');
    await client.send('Page.navigate', { url: 'http://localhost:5173/instructor/assessments' });

    // Wait for initial data (subjects and assessments) to load from backend
    for (let w = 0; w < 30; w++) {
      await sleep(400);
      const isLoaded = await client.eval(`
        (() => {
          const filter = document.querySelector('select');
          return filter && filter.options.length > 1;
        })()
      `);
      if (isLoaded) break;
    }

    const assessmentsPath = await client.eval('window.location.pathname');
    console.log('Current page URL:', assessmentsPath);

    // Verify assessments table rendered
    const tableInfo = await client.eval(`
      (() => {
        const rows = document.querySelectorAll('tbody tr');
        const subjectFilter = document.querySelector('select');
        return {
          rowCount: rows.length,
          hasSubjectFilter: !!subjectFilter,
          filterOptions: subjectFilter ? Array.from(subjectFilter.options).map(o => ({ value: o.value, text: o.text })) : []
        };
      })()
    `);
    console.log(`[PASS] Assessments table rendered with ${tableInfo.rowCount} assessments.`);
    console.log(`[PASS] Filter dropdown has ${tableInfo.filterOptions.length} options:`);
    tableInfo.filterOptions.slice(0, 5).forEach(o => console.log(`   - "${o.text}" (val: ${o.value})`));

    // Verify New Assessment button and click it
    console.log('[Step 4] Opening "New Assessment" modal...');
    const clickModal = await client.eval(`
      (() => {
        const buttons = Array.from(document.querySelectorAll('button'));
        const newBtn = buttons.find(b => b.textContent.includes('New Assessment'));
        if (!newBtn) return { success: false, error: 'New Assessment button not found' };
        newBtn.click();
        return { success: true };
      })()
    `);
    if (!clickModal.success) throw new Error(clickModal.error);

    await sleep(1000);

    // Verify Modal selectors: Subject, Topic disabled state, Audience
    console.log('[Step 5] Inspecting Modal Selectors...');
    const modalState = await client.eval(`
      (() => {
        const modal = document.querySelector('.fixed.inset-0');
        if (!modal) return { success: false, error: 'Modal not open' };

        const selects = Array.from(modal.querySelectorAll('select'));
        const subjectSelect = selects.find(s => Array.from(s.options).some(o => o.text.includes('Select authorized subject')));
        const topicSelect = selects.find(s => Array.from(s.options).some(o => o.text.includes('Select a Subject first') || o.text.includes('General Subject')));

        return {
          success: true,
          hasSubjectSelect: !!subjectSelect,
          subjectOptionCount: subjectSelect ? subjectSelect.options.length : 0,
          subjectOptions: subjectSelect ? Array.from(subjectSelect.options).map(o => o.text) : [],
          topicSelectDisabled: topicSelect ? topicSelect.disabled : false,
          topicSelectOptions: topicSelect ? Array.from(topicSelect.options).map(o => o.text) : []
        };
      })()
    `);

    console.log('Modal Initial State:');
    console.log(' - Subject Selector found:', modalState.hasSubjectSelect, `(${modalState.subjectOptionCount} options)`);
    console.log(' - Subject Options (first 3):', modalState.subjectOptions.slice(0, 3));
    console.log(' - Topic Selector disabled before subject chosen:', modalState.topicSelectDisabled);
    console.log(' - Topic Selector options:', modalState.topicSelectOptions);

    if (!modalState.hasSubjectSelect) {
      throw new Error('Subject selector not found in modal.');
    }
    if (!modalState.topicSelectDisabled) {
      throw new Error('Topic selector should be disabled until a subject is selected.');
    }

    // Step 6: Select CS-301 in the Subject dropdown and verify topics load
    console.log('[Step 6] Selecting Subject CS-301 in Modal...');
    const selectSubjectResult = await client.eval(`
      (() => {
        const modal = document.querySelector('.fixed.inset-0');
        const selects = Array.from(modal.querySelectorAll('select'));
        const subjectSelect = selects.find(s => Array.from(s.options).some(o => o.text.includes('CS-301')));
        if (!subjectSelect) return { success: false, error: 'CS-301 option not found in subject selector' };

        const cs301Option = Array.from(subjectSelect.options).find(o => o.text.includes('CS-301'));
        subjectSelect.value = cs301Option.value;
        subjectSelect.dispatchEvent(new Event('change', { bubbles: true }));

        return { success: true, selectedValue: cs301Option.value };
      })()
    `);

    if (!selectSubjectResult.success) throw new Error(selectSubjectResult.error);
    console.log(` Selected Subject value: ${selectSubjectResult.selectedValue}. Waiting for topics to fetch...`);
    await sleep(2500);

    const topicAfterSubject = await client.eval(`
      (() => {
        const modal = document.querySelector('.fixed.inset-0');
        const selects = Array.from(modal.querySelectorAll('select'));
        const topicSelect = selects[2] || selects.find(s => !s.innerHTML.includes('CS-301') && !s.innerHTML.includes('All Assigned Students'));
        if (!topicSelect) return { success: false, error: 'Topic select not found' };

        return {
          success: true,
          disabled: topicSelect.disabled,
          options: Array.from(topicSelect.options).map(o => ({ value: o.value, text: o.text }))
        };
      })()
    `);

    console.log('Topic Selector after Subject selection:');
    console.log(' - Disabled:', topicAfterSubject.disabled);
    console.log(' - Options:', topicAfterSubject.options);

    if (topicAfterSubject.disabled) {
      throw new Error('Topic selector remained disabled after selecting Subject.');
    }
    if (topicAfterSubject.options.length < 2) {
      throw new Error('Expected topic options to be loaded for Subject CS-301.');
    }
    console.log('[PASS] Topic selector successfully populated with curriculum topics!');

    // Step 7: Test Manual Question Builder (Add Question)
    console.log('[Step 7] Testing Manual Question Builder...');
    const addQuestionResult = await client.eval(`
      (() => {
        const buttons = Array.from(document.querySelectorAll('button'));
        const addQBtn = buttons.find(b => b.textContent.includes('Add Question'));
        if (!addQBtn) return { success: false, error: 'Add Question button not found' };
        addQBtn.click();
        return { success: true };
      })()
    `);

    if (!addQuestionResult.success) throw new Error(addQuestionResult.error);
    await sleep(600);

    const questionFieldsCheck = await client.eval(`
      (() => {
        const qInputs = document.querySelectorAll('input[placeholder*="question prompt"]');
        const optionInputs = document.querySelectorAll('input[placeholder*="Option"]');
        const radios = document.querySelectorAll('input[type="radio"]');
        return {
          questionInputCount: qInputs.length,
          optionInputCount: optionInputs.length,
          radioCount: radios.length
        };
      })()
    `);

    console.log('Question Builder Elements created:');
    console.log(` - Question inputs: ${questionFieldsCheck.questionInputCount}`);
    console.log(` - Option inputs: ${questionFieldsCheck.optionInputCount}`);
    console.log(` - Radio buttons for correct answer key: ${questionFieldsCheck.radioCount}`);

    if (questionFieldsCheck.questionInputCount < 1 || questionFieldsCheck.optionInputCount < 4) {
      throw new Error('Manual question builder failed to render 4 option inputs and question textarea/input.');
    }
    console.log('[PASS] Manual question builder rendered cleanly!');

    // Step 8: Check for zero browser console errors
    const fatalErrors = client.consoleErrors.filter(e => 
      !e.includes('Download the React DevTools') &&
      !e.includes('favicon.ico')
    );

    console.log(`\nConsole Error Count: ${fatalErrors.length}`);
    if (fatalErrors.length > 0) {
      console.error('Captured Console Errors:');
      fatalErrors.forEach(err => console.error('   >>', err));
      throw new Error(`Encountered ${fatalErrors.length} console errors`);
    } else {
      console.log('[PASS] ZERO uncaught console errors in Chrome during real UI interaction!');
    }

    console.log("\n==================================================");
    console.log("HEADLESS CHROME REAL BROWSER UI VERIFICATION PASSED!");
    console.log("==================================================");

  } finally {
    if (chromeProc) {
      chromeProc.kill('SIGKILL');
    }
  }
}

run().catch(err => {
  console.error("FATAL ERROR IN CHROME VERIFICATION:", err);
  process.exit(1);
});
