import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// The desk talks to the service through this proxy, so the browser only ever
// sees one origin and the service needs no CORS. `/api/documents` is forwarded
// as `/documents`. The target can be moved (the Playwright run uses :8001).
const apiTarget = process.env.HANDSHAKE_API_TARGET ?? 'http://localhost:8000'

// Vite allows one dev server per cache directory. The Playwright run gets its
// own, so it can run beside a dev server without the two sharing one cache.
const cacheDir = process.env.HANDSHAKE_VITE_CACHE ?? 'node_modules/.vite'

export default defineConfig({
  plugins: [react()],
  cacheDir,
  server: {
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  test: {
    include: ['src/**/*.test.ts'],
  },
})
