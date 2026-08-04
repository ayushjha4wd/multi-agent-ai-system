import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Lets the frontend call relative /api/... URLs in dev without
    // hitting CORS -- Vite forwards them to the FastAPI backend.
    // Override the target with VITE_API_BASE at build time for prod.
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
