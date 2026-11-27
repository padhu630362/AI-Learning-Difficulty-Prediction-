const http = require('http');
const path = require('path');
const { io } = require(path.resolve(__dirname, '../../frontend/node_modules/socket.io-client'));

// 1. Login to get token
const loginData = JSON.stringify({
  identifier: 'alex.miller@student.edu',
  password: 'StudentPass123!'
});

const req = http.request({
  hostname: '127.0.0.1',
  port: 5000,
  path: '/api/auth/login',
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(loginData)
  }
}, (res) => {
  let body = '';
  res.on('data', chunk => body += chunk);
  res.on('end', () => {
    const data = JSON.parse(body);
    const token = data.token;
    console.log('Got token for alex.miller:', !!token);

    // 2. Connect with WebSocket
    console.log('\n--- 1. Testing transports: [\"websocket\", \"polling\"] ---');
    const socket = io('http://127.0.0.1:5000', {
      auth: { token },
      transports: ['websocket', 'polling'],
      timeout: 5000
    });

    socket.on('connect', () => {
      console.log('SUCCESS: Connected! transport =', socket.io.engine.transport.name, 'ID =', socket.id);
      socket.disconnect();

      // 3. Connect with polling then upgrade
      console.log('\n--- 2. Testing transports: [\"polling\", \"websocket\"] ---');
      const socket2 = io('http://127.0.0.1:5000', {
        auth: { token },
        transports: ['polling', 'websocket'],
        timeout: 5000
      });

      socket2.on('connect', () => {
        console.log('SUCCESS: Connected! transport =', socket2.io.engine.transport.name, 'ID =', socket2.id);
        socket2.io.engine.on('upgrade', (transport) => {
          console.log('SUCCESS: Upgraded transport to:', transport.name);
        });
        setTimeout(() => {
          socket2.disconnect();
          process.exit(0);
        }, 1000);
      });

      socket2.on('connect_error', (err) => {
        console.error('ERROR socket2:', err.message);
        process.exit(1);
      });
    });

    socket.on('connect_error', (err) => {
      console.error('ERROR socket1:', err.message);
      process.exit(1);
    });
  });
});

req.on('error', (e) => {
  console.error('Login request failed:', e);
  process.exit(1);
});

req.write(loginData);
req.end();
