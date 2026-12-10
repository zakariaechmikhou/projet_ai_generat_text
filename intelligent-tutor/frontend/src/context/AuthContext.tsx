import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import * as apiService from '../services/api'
import { tokenStorage } from '../services/api'
import type { User } from '../types/api'

interface AuthState {
  user: User | null
  loading: boolean // vérification du jeton au démarrage
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, fullName: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  // On ne « charge » au démarrage que si un jeton existe déjà
  const [loading, setLoading] = useState(() => tokenStorage.get() !== null)

  // Au démarrage : si un jeton existe, on récupère le profil (le jeton peut avoir expiré)
  useEffect(() => {
    if (!tokenStorage.get()) return
    apiService
      .getMe()
      .then(setUser)
      .catch(() => tokenStorage.clear())
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await apiService.login(email, password)
    tokenStorage.set(access_token)
    setUser(await apiService.getMe())
  }, [])

  const register = useCallback(
    async (email: string, password: string, fullName: string) => {
      await apiService.register(email, password, fullName)
      await login(email, password)
    },
    [login],
  )

  const logout = useCallback(() => {
    tokenStorage.clear()
    setUser(null)
  }, [])

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading, login, register, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth doit être utilisé dans <AuthProvider>')
  return ctx
}
