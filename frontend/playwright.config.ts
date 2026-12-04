import { defineConfig } from '@playwright/test';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const python = fileURLToPath(new URL(process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python', import.meta.url));
const source = fileURLToPath(new URL('../src', import.meta.url));

export default defineConfig({
  testDir: './tests/e2e',
  outputDir: './test-results',
  use: { baseURL: 'http://127.0.0.1:5173', headless: true },
  webServer: [
    { command: `"${python}" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`, cwd: root, url: 'http://127.0.0.1:8000/api/v1/health', reuseExistingServer: false, env: { PYTHONPATH: source, BAUFORTSCHRITT_ENV: 'test' } },
    { command: 'npm run dev', url: 'http://127.0.0.1:5173', reuseExistingServer: false },
  ],
});
