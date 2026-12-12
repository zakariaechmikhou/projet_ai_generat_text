import { defineConfig } from '@playwright/test'

// Tests de bout en bout (phase 16.5) : un vrai navigateur pilote l'application complète.
// Ils lancent LEUR PROPRE backend (port 8001, base de TEST tutor_db_test) et frontend (port 5174) :
// les serveurs de développement (8000 / 5173) et la base de développement ne sont pas touchés.
// Prérequis : Docker lancé, et `pytest` lancé au moins une fois (il crée et remplit la base de test).
// Navigateur : Microsoft Edge déjà installé sur Windows (pas de téléchargement de navigateur).
// Usage (dans frontend/) :  npm run e2e

const TEST_DB = 'postgresql+psycopg://tutor:tutor_dev_password@localhost:5432/tutor_db_test'

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: 'http://localhost:5174',
    channel: 'msedge',
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: '..\\backend\\.venv\\Scripts\\python -m uvicorn app.main:app --port 8001',
      cwd: '../backend',
      url: 'http://localhost:8001/api/health',
      env: { DATABASE_URL: process.env.E2E_DATABASE_URL ?? TEST_DB, CORS_ORIGINS: 'http://localhost:5174' },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: 'npx vite --port 5174 --strictPort --bypass-lock',
      url: 'http://localhost:5174',
      env: { VITE_API_URL: 'http://localhost:8001/api' },
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
