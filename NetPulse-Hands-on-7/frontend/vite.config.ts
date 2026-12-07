import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const proxy = { '/devices': 'http://127.0.0.1:8006', '/analytics': 'http://127.0.0.1:8006' }

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
