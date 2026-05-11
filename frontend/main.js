const { app, BrowserWindow } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow = null;
let backendProcess = null;

const PYTHON = "C:\\Users\\40313\\AppData\\Local\\Programs\\Python\\Python312\\python.exe";

function startBackend() {
  backendProcess = spawn(PYTHON, [
    '-m', 'uvicorn', 'backend.main:app',
    '--host', '127.0.0.1', '--port', '8765'
  ], {
    cwd: path.join(__dirname, '..'),
    stdio: 'ignore',
    windowsHide: true,
  });
  backendProcess.on('error', (e) => console.error('Backend error:', e.message));
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200, height: 800, minWidth: 900, minHeight: 600,
    backgroundColor: '#0f0f23',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
    },
  });
  mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));
}

app.whenReady().then(() => {
  startBackend();
  createWindow();
});

app.on('window-all-closed', () => {
  if (backendProcess) backendProcess.kill();
  app.quit();
});
