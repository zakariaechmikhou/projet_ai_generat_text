import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ErrorBoundary } from './components/ErrorBoundary'
import { Layout } from './components/Layout'
import { AuthProvider, useAuth } from './context/AuthContext'
import { AdminPage, ProfilePage } from './pages/AccountPages'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { ChatPage } from './pages/ChatPage'
import { DashboardPage } from './pages/DashboardPage'
import { CorrectionPage, ExercisePage, GeneratorPage, ResultsPage } from './pages/ExercisePages'
import { ChapterPage, LibraryPage } from './pages/LibraryPages'
import { ProgressPage } from './pages/ProgressPage'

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
