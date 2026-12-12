// Types TypeScript correspondant aux schémas Pydantic du backend (app/schemas/*).

export type Role = 'student' | 'teacher' | 'admin'
export type Difficulty = 'easy' | 'medium' | 'hard'
export type QuestionType = 'mcq' | 'open'
export type Level = 'debutant' | 'intermediaire' | 'avance'
export type Intent =
  | 'CONCEPT_DEFINITION'
  | 'EXPLANATION'
  | 'EXERCISE_GENERATION'
  | 'ANSWER_CORRECTION'
  | 'COURSE_SUMMARY'
  | 'OTHER'

export interface User {
  id: string
  email: string
  full_name: string
  role: Role
  locale: string
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
}

export interface Subject {
  id: number
  slug: string
  name: string
  description: string | null
  chapter_count: number
}

export interface Chapter {
  id: number
  slug: string
  title: string
  position: number
  concepts: string[]
}

export interface ChapterDetail extends Chapter {
  subject_id: number
  subject_slug: string
  subject_name: string
  level: string | null
  sections: string[]
  content: string | null
}

// ---------- Chat ----------
export interface SourceRef {
  number: number
  chunk_id: string
  subject: string
  chapter: string
  chapter_title: string
  section: string
  source_path: string
  score: number
}

export interface ChatResponse {
  conversation_id: string
  message_id: string
  answer: string
  grounded: boolean
  sources: SourceRef[]
  citations_missing: boolean
  latency_s: number
  level_used: Level | null
  mode: 'grounded' | 'out_of_scope' | 'small_talk'
  intent: Intent | null
  intent_method: 'rules' | 'ml' | 'default' | null
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources: SourceRef[] | null
  created_at: string
}

export interface ConversationSummary {
  id: string
  title: string
  subject_id: number | null
  created_at: string
  updated_at: string
  message_count: number
}

export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[]
}

// ---------- Exercices ----------
export interface Choice {
  id: string
  text: string
}

export interface QuestionPublic {
  id: string
  position: number
  question_type: QuestionType
  statement: string
  choices: Choice[] | null
  max_points: number
  skill: string | null
}

export interface ExercisePublic {
  id: string
  title: string
  difficulty: Difficulty
  exercise_type: QuestionType
  chapter_id: number
  chapter_title: string
  created_at: string
  total_points: number
  questions: QuestionPublic[]
}

export interface ExerciseSummary {
  id: string
  title: string
  difficulty: Difficulty
  exercise_type: QuestionType
  chapter_title: string
  created_at: string
  question_count: number
  attempt_count: number
  best_percentage: number | null
}

export interface ExerciseRequest {
  subject: string
  chapter: string
  difficulty: Difficulty
  exercise_type: QuestionType
  n_questions: number
}

export interface SubmissionAnswer {
  question_id: string
  choice_ids?: string[]
  text?: string
  time_spent_sec?: number
}

export interface RubricCriterion {
  criterion: string
  points: number
  description: string
}

export interface QuestionWithKey extends QuestionPublic {
  correct_answer: { choice_ids?: string[]; text?: string }
  rubric: RubricCriterion[] | null
  explanation: string
  references: { number: number; section: string; source_path: string }[] | null
}

export interface CriterionScore {
  criterion: string
  awarded: number
  max: number
  justification: string | null
}

export interface QuestionResult {
  question: QuestionWithKey
  answer: { choice_ids?: string[]; text?: string }
  score: number
  max_points: number
  is_correct: boolean
  criteria_scores: CriterionScore[] | null
  errors: string[]
  feedback: string
  improvement: string | null
  grader: 'deterministic' | 'llm' | 'human'
}

export interface AttemptResult {
  attempt_id: string
  exercise_id: string
  exercise_title: string
  submitted_at: string
  total_score: number
  max_score: number
  percentage: number
  results: QuestionResult[]
}

// ---------- Administration ----------
export interface LLMUsageStat {
  feature: string
  model: string
  calls: number
  failures: number
  prompt_tokens: number
  completion_tokens: number
  avg_latency_s: number | null
}

// ---------- Administration et suivi des étudiants ----------
export interface AdminUser {
  id: string
  email: string
  full_name: string
  role: Role
  is_active: boolean
  created_at: string
  attempts: number
  average_score: number | null
  last_activity: string | null
}

export interface UserCreate {
  email: string
  full_name: string
  password: string
  role: Role
}

export interface UserUpdate {
  email?: string
  full_name?: string
  role?: Role
  is_active?: boolean
}

export interface StudentDetail {
  student: AdminUser
  overview: ProgressOverview
  chapters: ChapterProgress[]
}

export const ROLE_LABELS: Record<Role, string> = { student: 'Étudiant', teacher: 'Enseignant', admin: 'Administrateur' }

export const DIFFICULTY_LABELS: Record<Difficulty, string> = { easy: 'Facile', medium: 'Moyen', hard: 'Difficile' }
export const TYPE_LABELS: Record<QuestionType, string> = { mcq: 'QCM', open: 'Question ouverte' }
export const LEVEL_LABELS: Record<Level, string> = {
  debutant: 'Débutant',
  intermediaire: 'Intermédiaire',
  avance: 'Avancé',
}

// ---------- Progression (phase 13) ----------
export type ChapterStatus = 'non_commence' | 'a_retravailler' | 'en_cours' | 'maitrise'

export interface ConceptStat {
  concept: string
  answers: number
  success_rate: number
}

export interface ChapterProgress {
  chapter_id: number
  chapter_slug: string
  chapter_title: string
  subject_slug: string
  subject_name: string
  position: number
  status: ChapterStatus
  mastery: number | null
  exercises_done: number
  answers: number
  correct_answers: number
  avg_score: number | null
  weak_concepts: ConceptStat[]
  updated_at: string | null
  ml_success_probability: number | null // phase 14 : modèle Random Forest
}

export interface SubjectProgress {
  subject_id: number
  subject_slug: string
  subject_name: string
  chapters_total: number
  chapters_started: number
  chapters_mastered: number
  mastery: number | null
}

export interface ScorePoint {
  attempt_id: string
  submitted_at: string
  percentage: number
  exercise_title: string
  chapter_title: string
}

export interface ProgressOverview {
  exercises_done: number
  attempts: number
  answers: number
  average_score: number | null
  chapters_started: number
  chapters_mastered: number
  subjects: SubjectProgress[]
  timeline: ScorePoint[]
  to_improve: ChapterProgress[]
  mastered: ChapterProgress[]
}

export interface Recommendation {
  id: string
  chapter_id: number
  chapter_slug: string
  chapter_title: string
  subject_slug: string
  concept: string | null
  reason: string
  source: string
  is_done: boolean
  created_at: string
}

export const STATUS_LABELS: Record<ChapterStatus, string> = {
  non_commence: 'Non commencé',
  a_retravailler: 'À retravailler',
  en_cours: 'En cours',
  maitrise: 'Maîtrisé',
}
