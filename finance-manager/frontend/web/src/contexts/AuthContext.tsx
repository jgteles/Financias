import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import api from '../services/api'
import type { AuthResponse, User } from '../types/auth'

type AuthContextValue = {
  user: User | null
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: { email: string; username: string; password: string }) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const access = localStorage.getItem('accessToken')
    if (!access) {
      setIsLoading(false)
      return
    }
    api.get<User>('/auth/profile/').then((response) => setUser(response.data)).catch(() => {
      localStorage.removeItem('accessToken')
      localStorage.removeItem('refreshToken')
    }).finally(() => setIsLoading(false))
  }, [])

  const storeSession = (data: AuthResponse) => {
    localStorage.setItem('accessToken', data.access)
    localStorage.setItem('refreshToken', data.refresh)
    setUser(data.user)
  }

  const login = async (email: string, password: string) => {
    const response = await api.post<AuthResponse>('/auth/login/', { email, password })
    storeSession(response.data)
  }

  const register = async (data: { email: string; username: string; password: string }) => {
    const response = await api.post<AuthResponse>('/auth/register/', data)
    storeSession(response.data)
  }

  const logout = async () => {
    const refresh = localStorage.getItem('refreshToken')
    if (refresh) await api.post('/auth/logout/', { refresh }).catch(() => undefined)
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, isLoading, login, register, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth deve ser usado dentro de AuthProvider')
  return context
}
