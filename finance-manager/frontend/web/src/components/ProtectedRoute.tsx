import { Flex, Spin, Typography } from 'antd'
import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function ProtectedRoute() {
  const { user, isLoading } = useAuth()
  if (isLoading) return <Flex className="route-loading" vertical align="center" justify="center" gap="middle"><Spin size="large" /><Typography.Text type="secondary">Carregando...</Typography.Text></Flex>
  return user ? <Outlet /> : <Navigate to="/login" replace />
}
