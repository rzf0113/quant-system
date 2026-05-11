const { spawn, execSync } = require('child_process');
const path = require('path');
const net = require('net');

const PYTHON = "C:\\Users\\40313\\AppData\\Local\\Programs\\Python\\Python312\\python.exe";
const ELECTRON = path.join(__dirname, 'frontend', 'node_modules', 'electron', 'dist', 'electron.exe');
const FRONTEND = path.join(__dirname, 'frontend', 'main.js');

// Kill old process on port 8765
try {
  const result = execSync(
    `netstat -ano | findstr ":8765" | findstr "LISTENING"`,
    { encoding: 'utf8', timeout: 3000 }
  );
  const lines = result.trim().split('\n');
  for (const line of lines) {
    const parts = line.trim().split(/\s+/);
    const pid = parts[parts.length - 1];
    if (pid && /^\d+$/.test(pid)) {
      try { process.kill(parseInt(pid)); console.log(`Killed old process ${pid}`); } catch {}
    }
  }
} catch {}

const backend = spawn(PYTHON, [
  '-m', 'uvicorn', 'backend.main:app',
  '--host', '127.0.0.1', '--port', '8765'
], { cwd: __dirname, stdio: 'pipe', windowsHide: true });

backend.stdout.on('data', d => process.stdout.write('[backend] ' + d));
backend.stderr.on('data', d => process.stderr.write('[backend] ' + d));
backend.on('error', e => console.error('Backend failed:', e.message));

console.log('Waiting for backend...');
setTimeout(() => {
  console.log('Starting frontend...');
  const frontend = spawn(ELECTRON, [FRONTEND], {
    stdio: 'inherit',
    windowsHide: false,
  });
  frontend.on('close', () => { backend.kill(); process.exit(); });
}, 5000);
