import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function ProtectedRoute() {
  const { user, isLoading } = useAuth()
  if (isLoading) return <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">Carregando...</div>
  return user ? <Outlet /> : <Navigate to="/login" replace />
}
