import { useEffect, useState } from 'react'
import { getHealth, type HealthResponse } from './services/api'

// Page temporaire de la phase 2 : vérifie la connexion frontend → backend → bases.
export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setError("Impossible de joindre l'API (http://localhost:8000). Le backend est-il lancé ?"))
  }, [])

  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="w-full max-w-md rounded-2xl bg-white shadow-lg overflow-hidden">
        <header className="bg-navy-900 px-6 py-5">
          <h1 className="text-xl font-bold text-white">Tuteur Pédagogique Intelligent</h1>
          <p className="text-turquoise-400 text-sm">Phase 2 — vérification de l'environnement</p>
        </header>

        <section className="p-6 space-y-3">
          {error && <p className="rounded-lg bg-red-50 p-3 text-red-700 text-sm">{error}</p>}
          {!health && !error && <p className="text-slate-500">Connexion à l'API…</p>}
          {health && (
            <>
              <StatusRow label="API FastAPI" value="ok" />
              {Object.entries(health.services).map(([name, value]) => (
                <StatusRow key={name} label={name === 'postgres' ? 'PostgreSQL' : 'Qdrant'} value={value} />
              ))}
            </>
          )}
        </section>
      </div>
    </main>
  )
}

function StatusRow({ label, value }: { label: string; value: string }) {
  const ok = value === 'ok'
  return (
    <div className="flex items-center justify-between rounded-lg border border-slate-200 px-4 py-3">
      <span className="font-medium">{label}</span>
      <span
        className={`rounded-full px-3 py-1 text-xs font-semibold ${
          ok ? 'bg-turquoise-500/15 text-turquoise-500' : 'bg-red-100 text-red-700'
        }`}
      >
        {ok ? '✓ connecté' : value}
      </span>
    </div>
  )
}
