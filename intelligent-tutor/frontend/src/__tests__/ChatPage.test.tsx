import { StrictMode } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ChatPage } from '../pages/ChatPage'

vi.mock('../services/api', async (importOriginal) => {
  const original = await importOriginal<typeof import('../services/api')>()
  return {
    ...original,
    getConversations: vi.fn().mockResolvedValue([]),
    getSubjects: vi.fn().mockResolvedValue([{ id: 1, slug: 'python', name: 'Python', description: null, chapter_count: 5 }]),
  }
})

describe('ChatPage', () => {
  beforeEach(() => {
    // Comme dans les navigateurs Chromium récents : scrollIntoView renvoie une Promise.
    // (Régression du 2026-12-11 : « destroy is not a function » quand l'effet la renvoyait.)
    window.HTMLElement.prototype.scrollIntoView = vi.fn(() => Promise.resolve()) as unknown as typeof window.HTMLElement.prototype.scrollIntoView
  })

  it("s'affiche sans planter", async () => {
    // StrictMode comme dans main.tsx : React monte, démonte puis remonte les composants en développement,
    // ce qui appelle les fonctions de nettoyage des effets (et révèle les effets mal écrits).
    render(<StrictMode><MemoryRouter><ChatPage /></MemoryRouter></StrictMode>)
    expect(await screen.findByText('Pose ta question au tuteur')).toBeTruthy()
    await waitFor(() => expect(screen.getByRole('option', { name: 'Python' })).toBeTruthy())
  })
})
