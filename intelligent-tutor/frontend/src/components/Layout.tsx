import { Suspense, useState } from 'react'
import { NavLink, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { ErrorBoundary } from './ErrorBoundary'
import { Spinner } from './ui'

const NAV = [
  { to: '/', label: 'Tableau de bord', icon: '📊' },
  { to: '/chat', label: 'Chat IA', icon: '💬' },
  { to: '/cours', label: 'Bibliothèque des cours', icon: '📚' },
  { to: '/exercices/nouveau', label: 'Générer un exercice', icon: '✨' },
  { to: '/progression', label: 'Ma progression', icon: '📈' },
  { to: '/resultats', label: 'Mes résultats', icon: '🏆' },
  { to: '/profil', label: 'Mon profil', icon: '👤' },
]

/** Mise en page des pages connectées : barre latérale + contenu. Redirige vers /login si non connecté. */
export function Layout() {
  const { user, loading, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(false)

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner label="Chargement…" />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />

  const items = [
    ...NAV,
    ...(user.role !== 'student' ? [{ to: '/suivi', label: 'Suivi des étudiants', icon: '📋' }] : []),
    ...(user.role === 'admin' ? [{ to: '/admin', label: 'Administration', icon: '🛠️' }] : []),
  ]

  return (
    <div className="min-h-screen md:flex">
      {/* Barre du haut (mobile) */}
      <header className="flex items-center justify-between bg-navy-900 px-4 py-3 text-white md:hidden">
        <span className="font-bold">Tuteur IA</span>
        <button onClick={() => setOpen(!open)} aria-label="Menu" className="text-2xl">
          ☰
        </button>
      </header>

      <aside className={`${open ? 'block' : 'hidden'} w-full bg-navy-900 text-white md:sticky md:top-0 md:block md:h-screen md:w-64 md:shrink-0`}>
        <div className="hidden px-6 py-6 md:block">
          <p className="text-lg font-bold">Tuteur Pédagogique</p>
          <p className="text-sm text-turquoise-400">Intelligent</p>
        </div>
        <nav className="space-y-1 px-3 py-2">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${
                  isActive ? 'bg-turquoise-500 font-semibold text-white' : 'text-slate-300 hover:bg-navy-800 hover:text-white'
                }`
              }
            >
              <span aria-hidden>{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-navy-800 px-6 py-4 text-sm md:absolute md:bottom-0 md:w-64">
          <p className="truncate font-medium">{user.full_name}</p>
          <p className="truncate text-xs text-slate-400">{user.email}</p>
          <button
            onClick={() => {
              logout()
              navigate('/login')
            }}
            className="mt-2 text-xs text-turquoise-400 hover:underline"
          >
            Se déconnecter
          </button>
        </div>
      </aside>

      <main className="flex-1 p-4 md:p-8">
        <div className="mx-auto max-w-6xl">
          {/* key = page : la barrière se réinitialise quand on change de page */}
          <ErrorBoundary key={location.pathname}>
            {/* Pages chargées à la demande (phase 17) : le menu reste affiché pendant le chargement */}
            <Suspense fallback={<Spinner label="Chargement de la page…" />}>
              <Outlet />
            </Suspense>
          </ErrorBoundary>
        </div>
      </main>
    </div>
  )
}
