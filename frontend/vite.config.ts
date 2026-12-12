/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // در توسعه، مسیرهای نسبی (BASE_URL خالی) از همین سرور به بک‌اند محلی
  // پروکسی می‌شوند تا بدون CORS و بدون localhost در مرورگر کار کنند.
  server: {
    proxy: {
      '/v1': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    includeSource: ['src/**/*.{ts,tsx}'],
    // Force the React development build in tests: NODE_ENV=production leaks in
    // from some shells and the prod build has no React.act, which breaks RTL.
    env: { NODE_ENV: 'test' },
  },
})
