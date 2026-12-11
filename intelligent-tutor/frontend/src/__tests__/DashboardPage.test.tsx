import { StrictMode } from 'react'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import { DashboardPage } from '../pages/DashboardPage'

vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: { full_name: 'Sara Test' } }) }))
vi.mock('../services/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../services/api')>()),
  getProgress: vi.fn().mockResolvedValue({
    exercises_done: 1, attempts: 2, answers: 4, average_score: 50, chapters_started: 1, chapters_mastered: 0,
    subjects: [{ subject_id: 1, subject_slug: 'python', subject_name: 'Python', chapters_total: 5, chapters_started: 1, chapters_mastered: 0, mastery: 0.3 }],
    timeline: [{ attempt_id: 'a', submitted_at: '2026-12-11T10:00:00Z', percentage: 50, exercise_title: 'QCM', chapter_title: 'POO' }],
    to_improve: [{ chapter_id: 4, chapter_slug: 'poo', chapter_title: 'Programmation orientée objet', subject_slug: 'python', subject_name: 'Python',
      position: 4, status: 'a_retravailler', mastery: 0.3, exercises_done: 1, answers: 4, correct_answers: 2, avg_score: 50, weak_concepts: [], updated_at: null }],
    mastered: [],
  }),
  getRecommendations: vi.fn().mockResolvedValue([{ id: 'r1', chapter_id: 4, chapter_slug: 'poo', chapter_title: 'POO', subject_slug: 'python',
    concept: 'Héritage', reason: 'Notion « Héritage » : 0 % de réussite sur 2 réponses.', source: 'rules', is_done: false, created_at: '' }]),
}))

it('affiche statistiques, chapitres à travailler et recommandations', async () => {
  render(<StrictMode><MemoryRouter><DashboardPage /></MemoryRouter></StrictMode>)
  expect(await screen.findByText('50 %')).toBeTruthy()
  expect(screen.getByText('Programmation orientée objet')).toBeTruthy()
  expect(screen.getByText('À retravailler')).toBeTruthy()
  expect(await screen.findByText(/Notion « Héritage »/)).toBeTruthy()
  expect(screen.getByRole('link', { name: /S'entraîner/ }).getAttribute('href')).toBe('/exercices/nouveau?subject=python&chapter=poo')
})
