import { defineConfig, devices } from '@playwright/test';

const python = process.platform === 'win32' ? '..\\.venv\\Scripts\\python.exe' : (process.env.PRIVACY_SLATE_PYTHON ?? '../.venv/bin/python');

export default defineConfig({
  testDir: './tests/e2e', timeout: 40000, fullyParallel: false, workers: 1,
  reporter: [['list'], ['json', { outputFile: '../reports/frontend-e2e.json' }]],
  use: { baseURL: 'http://127.0.0.1:5173', trace: 'off', screenshot: 'off', ...devices['Desktop Chrome'], permissions: ['clipboard-read', 'clipboard-write'], ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) },
  webServer: [
    { command: `${python} -m uvicorn backend.app.main:app --app-dir .. --host 127.0.0.1 --port 8000 --no-access-log`, url: 'http://127.0.0.1:8000/api/v1/health', reuseExistingServer: !process.env.CI, timeout: 45000 },
    { command: 'npm run dev', url: 'http://127.0.0.1:5173', reuseExistingServer: !process.env.CI, timeout: 45000 },
  ],
});
