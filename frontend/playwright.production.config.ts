import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/production', outputDir: './test-results/production', workers: 1, timeout: 45000,
  reporter: [['list'], ['json', { outputFile: '../reports/production-offline-e2e.json' }]],
  use: { ...devices['Desktop Chrome'], baseURL: 'http://127.0.0.1:8010', trace: 'off', screenshot: 'off' },
  webServer: { command: '.\\.venv-cpu\\Scripts\\python.exe backend/scripts/serve_offline_check.py --port 8010', cwd: '..', url: 'http://127.0.0.1:8010/api/v1/health', reuseExistingServer: !process.env.CI, timeout: 45000 },
});
