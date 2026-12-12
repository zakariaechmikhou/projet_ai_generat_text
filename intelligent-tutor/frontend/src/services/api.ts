import axios, { AxiosError } from 'axios'
import type {
  AdminUser,
  AttemptResult,
  ChapterDetail,
  Chapter,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  ExercisePublic,
  ExerciseRequest,
  ExerciseSummary,
  Level,
  LLMUsageStat,
  ChapterProgress,
  ProgressOverview,
  Recommendation,
  Subject,
  StudentDetail,
  SubmissionAnswer,
  TokenResponse,
  User,
  UserCreate,
  UserUpdate,
} from '../types/api'

const TOKEN_KEY = 'tutor_token'

export const tokenStorage = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

// URL de l'API FastAPI (surchargeable via frontend/.env : VITE_API_URL=...)
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api',
  timeout: 120_000, // génération et correction peuvent prendre plusieurs dizaines de secondes
})

// Ajoute le jeton JWT à chaque requête
api.interceptors.request.use((config) => {
  const token = tokenStorage.get()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Jeton expiré ou invalide → déconnexion et retour à la page de connexion
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401 && tokenStorage.get()) {
      tokenStorage.clear()
      window.location.assign('/login?expired=1')
    }
    return Promise.reject(error)
  },
)

/** Message d'erreur lisible à partir d'une erreur Axios (détail FastAPI ou validation Pydantic). */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) return "Impossible de joindre le serveur. L'API est-elle lancée ?"
    const detail = (error.response.data as { detail?: unknown })?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail.map((d: { msg?: string }) => d.msg?.replace('Value error, ', '')).join(' · ')
    }
    if (error.code === 'ECONNABORTED') return 'Le serveur met trop de temps à répondre. Réessaie.'
  }
  return 'Une erreur inattendue est survenue.'
}

// ---------- Authentification ----------
export async function register(email: string, password: string, fullName: string): Promise<User> {
  return (await api.post<User>('/auth/register', { email, password, full_name: fullName })).data
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  // Formulaire OAuth2 : "username" contient l'email
  const form = new URLSearchParams({ username: email, password })
  return (await api.post<TokenResponse>('/auth/login', form)).data
}

export async function getMe(): Promise<User> {
  return (await api.get<User>('/auth/me')).data
}

// ---------- Matières ----------
export async function getSubjects(): Promise<Subject[]> {
  return (await api.get<Subject[]>('/subjects')).data
}

export async function getChapters(subjectId: number): Promise<Chapter[]> {
  return (await api.get<Chapter[]>(`/subjects/${subjectId}/chapters`)).data
}

export async function getChapter(chapterId: number): Promise<ChapterDetail> {
  return (await api.get<ChapterDetail>(`/chapters/${chapterId}`)).data
}

// ---------- Chat ----------
export async function sendChat(params: {
  message: string
  conversation_id?: string | null
  subject?: string | null
  level?: Level | null
}): Promise<ChatResponse> {
  return (await api.post<ChatResponse>('/chat', params)).data
}

export async function getConversations(): Promise<ConversationSummary[]> {
  return (await api.get<ConversationSummary[]>('/chat/history')).data
}

export async function getConversation(id: string): Promise<ConversationDetail> {
  return (await api.get<ConversationDetail>(`/chat/conversations/${id}`)).data
}

// ---------- Exercices ----------
export async function generateExercise(request: ExerciseRequest): Promise<ExercisePublic> {
  return (await api.post<ExercisePublic>('/exercises/generate', request)).data
}

export async function getExercises(): Promise<ExerciseSummary[]> {
  return (await api.get<ExerciseSummary[]>('/exercises')).data
}

export async function getExercise(id: string): Promise<ExercisePublic> {
  return (await api.get<ExercisePublic>(`/exercises/${id}`)).data
}

export async function submitExercise(id: string, answers: SubmissionAnswer[], startedAt: string): Promise<AttemptResult> {
  return (await api.post<AttemptResult>(`/exercises/${id}/submit`, { answers, started_at: startedAt })).data
}

export async function getCorrection(attemptId: string): Promise<AttemptResult> {
  return (await api.get<AttemptResult>(`/correction/${attemptId}`)).data
}

// ---------- Administration ----------
export async function getUsers(): Promise<AdminUser[]> {
  return (await api.get<AdminUser[]>('/admin/users')).data
}

export async function createUser(data: UserCreate): Promise<AdminUser> {
  return (await api.post<AdminUser>('/admin/users', data)).data
}

export async function updateUser(id: string, data: UserUpdate): Promise<AdminUser> {
  return (await api.patch<AdminUser>(`/admin/users/${id}`, data)).data
}

export async function setUserPassword(id: string, newPassword: string): Promise<void> {
  await api.put(`/admin/users/${id}/password`, { new_password: newPassword })
}

// Suivi des étudiants (administrateur ou enseignant)
export async function getStudents(): Promise<AdminUser[]> {
  return (await api.get<AdminUser[]>('/admin/students')).data
}

export async function getStudentDetail(id: string): Promise<StudentDetail> {
  return (await api.get<StudentDetail>(`/admin/students/${id}`)).data
}

export async function getStudentAttempt(attemptId: string): Promise<AttemptResult> {
  return (await api.get<AttemptResult>(`/admin/attempts/${attemptId}`)).data
}

export async function getLLMUsage(): Promise<LLMUsageStat[]> {
  return (await api.get<LLMUsageStat[]>('/admin/llm-usage')).data
}

// ---------- Progression (phase 13) ----------
export async function getProgress(): Promise<ProgressOverview> {
  return (await api.get<ProgressOverview>('/progress')).data
}

export async function getChaptersProgress(allChapters = false): Promise<ChapterProgress[]> {
  return (await api.get<ChapterProgress[]>('/progress/chapters', { params: { all_chapters: allChapters } })).data
}

export async function getRecommendations(): Promise<Recommendation[]> {
  return (await api.get<Recommendation[]>('/recommendations')).data
}

export async function markRecommendationDone(id: string): Promise<void> {
  await api.post(`/recommendations/${id}/done`)
}
