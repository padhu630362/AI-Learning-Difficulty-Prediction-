const http = require('http');
const path = require('path');
const { io } = require(path.resolve(__dirname, '../../frontend/node_modules/socket.io-client'));

const accounts = [
  { role: 'student', email: 'alex.miller@student.edu', pass: 'StudentPass123!' },
  { role: 'instructor', email: 'sarah.smith@university.edu', pass: 'InstructorPass123!' },
  { role: 'admin', email: 'admin@university.edu', pass: 'AdminPass123!' }
];

function login(email, password) {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify({ identifier: email, password });
    const req = http.request({
      hostname: '127.0.0.1',
      port: 5000,
      path: '/api/auth/login',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(data)
      }
    }, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(body);
          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(parsed);
          } else {
            reject(new Error(`Login failed (${res.statusCode}): ${parsed.error || body}`));
          }
        } catch (e) {
          reject(e);
        }
      });
    });
    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

function testSocket(token, userLabel) {
  return new Promise((resolve, reject) => {
    const socket = io('http://127.0.0.1:5000', {
      auth: { token },
      transports: ['polling', 'websocket'],
      timeout: 5000
    });

    let upgraded = false;

    socket.on('connect', () => {
      const initialTransport = socket.io.engine.transport.name;
      socket.io.engine.on('upgrade', (transport) => {
        upgraded = true;
        socket.disconnect();
        resolve({ initialTransport, finalTransport: transport.name });
      });

      // If already websocket or upgrade takes a moment
      setTimeout(() => {
        if (!upgraded) {
          const finalTransport = socket.io.engine.transport.name;
          socket.disconnect();
          resolve({ initialTransport, finalTransport });
        }
      }, 1200);
    });

    socket.on('connect_error', (err) => {
      socket.disconnect();
      reject(new Error(`Socket connect_error for ${userLabel}: ${err.message}`));
    });
  });
}

async function run() {
  console.log('=== MULTI-ROLE LOGIN & SOCKET.IO VERIFICATION ===\n');
  let allPassed = true;

  for (const acc of accounts) {
    try {
      process.stdout.write(`Testing [${acc.role}] ${acc.email} ... `);
      const res = await login(acc.email, acc.pass);
      const user = res.user;
      const token = res.token;

      if (!token) throw new Error('No token returned');
      const expectedRole = acc.role.startsWith('admin') ? 'admin' : acc.role;
      if (user.role !== expectedRole) throw new Error(`Role mismatch: expected ${expectedRole}, got ${user.role}`);

      const sockRes = await testSocket(token, acc.email);
      console.log(`PASSED! User: ${user.full_name || user.username} (${user.email}, Role: ${user.role}) | Socket: ${sockRes.initialTransport} -> ${sockRes.finalTransport}`);
    } catch (err) {
      allPassed = false;
      console.log(`FAILED! ${err.message}`);
    }
  }

  if (allPassed) {
    console.log('\nALL ROLE AUTHENTICATIONS & SOCKET CONNECTIONS PASSED WITH 100% SUCCESS.');
    process.exit(0);
  } else {
    console.error('\nSOME CHECKS FAILED.');
    process.exit(1);
  }
}

run();
