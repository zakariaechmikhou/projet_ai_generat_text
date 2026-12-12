import { lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ErrorBoundary } from './components/ErrorBoundary'
import { Layout } from './components/Layout'
import { AuthProvider, useAuth } from './context/AuthContext'
import { LoginPage, RegisterPage } from './pages/AuthPages'

// Découpage du code (phase 17) : chaque groupe de pages est un fichier JS séparé, téléchargé
// seulement quand on ouvre la page. Recharts (graphiques) et react-markdown (cours, chat) ne
// sont plus dans le premier téléchargement. Les pages de connexion restent dans le paquet principal.
const page = <K extends string>(load: () => Promise<Record<K, React.ComponentType>>, name: K) =>
  lazy(() => load().then((m) => ({ default: m[name] })))
const AdminPage = page(() => import('./pages/AccountPages'), 'AdminPage')
const ProfilePage = page(() => import('./pages/AccountPages'), 'ProfilePage')
const ChatPage = page(() => import('./pages/ChatPage'), 'ChatPage')
const DashboardPage = page(() => import('./pages/DashboardPage'), 'DashboardPage')
const GeneratorPage = page(() => import('./pages/ExercisePages'), 'GeneratorPage')
const ExercisePage = page(() => import('./pages/ExercisePages'), 'ExercisePage')
const CorrectionPage = page(() => import('./pages/ExercisePages'), 'CorrectionPage')
const ResultsPage = page(() => import('./pages/ExercisePages'), 'ResultsPage')
const LibraryPage = page(() => import('./pages/LibraryPages'), 'LibraryPage')
const ChapterPage = page(() => import('./pages/LibraryPages'), 'ChapterPage')
const ProgressPage = page(() => import('./pages/ProgressPage'), 'ProgressPage')

function AdminOnly() {
  const { user } = useAuth()
  return user?.role === 'admin' ? <AdminPage /> : <Navigate to="/" replace />
}

export default function App() {
  return (
    <ErrorBoundary>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/inscription" element={<RegisterPage />} />
          {/* Pages accessibles uniquement connecté (Layout redirige vers /login sinon) */}
          <Route element={<Layout />}>
            <Route index element={<DashboardPage />} />
            <Route path="chat" element={<ChatPage />} />
            <Route path="cours" element={<LibraryPage />} />
            <Route path="cours/chapitre/:chapterId" element={<ChapterPage />} />
            <Route path="exercices/nouveau" element={<GeneratorPage />} />
            <Route path="exercices/:exerciseId" element={<ExercisePage />} />
            <Route path="correction/:attemptId" element={<CorrectionPage />} />
            <Route path="resultats" element={<ResultsPage />} />
            <Route path="progression" element={<ProgressPage />} />
            <Route path="profil" element={<ProfilePage />} />
            <Route path="admin" element={<AdminOnly />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
    </ErrorBoundary>
  )
}
