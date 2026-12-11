import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 관제 웹: http://localhost:5173
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
})
