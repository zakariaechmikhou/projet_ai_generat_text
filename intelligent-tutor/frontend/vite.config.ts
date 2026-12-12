/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // Scrutation des fichiers : sur cette machine Windows, la détection native des modifications
    // s'est arrêtée plusieurs fois (ancien code servi). La scrutation est plus fiable.
    watch: { usePolling: true, interval: 300 },
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.tsx'],
  },
})
