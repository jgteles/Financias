import { BarChartOutlined, BankOutlined, DashboardOutlined, LineChartOutlined, LogoutOutlined, MenuFoldOutlined, MenuUnfoldOutlined } from '@ant-design/icons'
import { Button, Layout, Menu } from 'antd'
import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

const pages = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: 'Visão geral' },
  { key: '/contas', icon: <BankOutlined />, label: 'Contas' },
  { key: '/gastos', icon: <BarChartOutlined />, label: 'Gastos' },
  { key: '/investimentos', icon: <LineChartOutlined />, label: 'Investimentos' },
]

export default function AppLayout() {
  const { user, logout } = useAuth()
  const [collapsed, setCollapsed] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()

  const handleLogout = async () => { await logout(); window.location.assign('/login') }
  const toggleLabel = collapsed ? 'Abrir menu' : 'Fechar menu'

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Layout.Sider
        className="app-sider"
        theme="light"
        width={224}
        collapsedWidth={0}
        collapsible
        trigger={null}
        collapsed={collapsed}
      >
        <div className="app-brand">Finance Manager</div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          onClick={({ key }: { key: string }) => navigate(key)}
          items={pages}
        />
        <Button className="app-logout" type="text" icon={<LogoutOutlined />} onClick={() => void handleLogout()}>Sair</Button>
      </Layout.Sider>
      <Layout>
        <Layout.Header className="app-header">
          <span className="app-header-brand">Finance Manager</span>
          <Button
            className="app-toggle" aria-label={toggleLabel} title={toggleLabel} type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed((value) => !value)}
          />
          <div className="app-user">
            <strong>{user?.first_name || user?.username || 'Usuário'}</strong>
            <span>{user?.email}</span>
          </div>
          <Button className="app-header-logout" type="text" aria-label="Sair" title="Sair" icon={<LogoutOutlined />} onClick={() => void handleLogout()} />
        </Layout.Header>
        <Layout.Content className="app-content"><Outlet /></Layout.Content>
      </Layout>
      <nav className="app-tabs" aria-label="Páginas">
        {pages.map((page) => <NavLink key={page.key} to={page.key}>{page.icon}<span>{page.label}</span></NavLink>)}
      </nav>
    </Layout>
  )
}
