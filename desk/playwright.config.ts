// The one browser test that crosses the boundary: it starts its own service
// and desk on ports of their own (8001 and 5174), so it runs even while the
// dev servers (8000 and 5173) are up, and never reuses a server it did not start.
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from '@playwright/test'

// A fresh, empty database for every run. Re-uploading identical bytes returns
// the earlier document with its earlier decisions, so a reused database would
// start the test from someone else's state. Workers load this file again; the
// env var makes them reuse the path the main process chose.
process.env.HANDSHAKE_E2E_DB ??= join(mkdtempSync(join(tmpdir(), 'handshake-e2e-')), 'handshake.sqlite3')

const serviceDir = fileURLToPath(new URL('../service', import.meta.url))

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://localhost:5174',
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: `${serviceDir}/.venv/bin/uvicorn app.main:app --port 8001`,
      cwd: serviceDir,
      url: 'http://localhost:8001/health',
      env: { HANDSHAKE_DB_PATH: process.env.HANDSHAKE_E2E_DB },
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command: 'npx vite --port 5174 --strictPort',
      url: 'http://localhost:5174',
      env: { HANDSHAKE_API_TARGET: 'http://localhost:8001', HANDSHAKE_VITE_CACHE: 'node_modules/.vite-e2e' },
      reuseExistingServer: false,
      timeout: 30_000,
    },
  ],
})
