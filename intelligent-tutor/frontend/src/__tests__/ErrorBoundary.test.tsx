import { render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { ErrorBoundary } from '../components/ErrorBoundary'

function Broken(): never {
  throw new Error('panne simulée')
}

it('affiche un message au lieu d’une page blanche quand un composant plante', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  render(<ErrorBoundary><Broken /></ErrorBoundary>)
  expect(screen.getByText('Cette page a rencontré un problème')).toBeTruthy()
  expect(screen.getByText('panne simulée')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Recharger la page' })).toBeTruthy()
})
