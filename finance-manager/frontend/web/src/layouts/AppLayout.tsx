import { BarChartOutlined, BankOutlined, DashboardOutlined, LineChartOutlined, LogoutOutlined, MenuFoldOutlined, MenuUnfoldOutlined } from '@ant-design/icons'
import { Button, Layout, Menu, Space, Typography } from 'antd'
import { useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function AppLayout() {
  const { user, logout } = useAuth()
  const [collapsed, setCollapsed] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()

  const handleLogout = async () => { await logout(); window.location.assign('/login') }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Layout.Sider
        className="app-sider"
        breakpoint="lg"
        collapsedWidth={0}
        collapsible
        trigger={null}
        collapsed={collapsed}
        onCollapse={setCollapsed}
      >
        <div className="app-brand"><Typography.Title level={5} style={{ color: 'white', margin: 0 }}>Finance Manager</Typography.Title></div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          onClick={({ key }: { key: string }) => navigate(key)}
          items={[
            { key: '/dashboard', icon: <DashboardOutlined />, label: 'Visão geral' },
            { key: '/contas', icon: <BankOutlined />, label: 'Contas' },
            { key: '/gastos', icon: <BarChartOutlined />, label: 'Gastos' },
            { key: '/investimentos', icon: <LineChartOutlined />, label: 'Investimentos' },
          ]}
        />
        <Button type="text" icon={<LogoutOutlined />} onClick={() => void handleLogout()} style={{ position: 'absolute', bottom: 16, left: 16, color: '#d8e9e1' }}>Sair</Button>
      </Layout.Sider>
      <Layout>
        <Layout.Header className="app-header">
          <Space style={{ width: '100%', justifyContent: 'space-between' }}>
            <Button
              aria-label={collapsed ? 'Expandir navegação' : 'Recolher navegação'}
              title={collapsed ? 'Expandir navegação' : 'Recolher navegação'}
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed((value) => !value)}
            />
            <Space direction="vertical" size={0} align="end">
              <Typography.Text strong>{user?.first_name || user?.username || 'Usuário'}</Typography.Text>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>{user?.email}</Typography.Text>
            </Space>
          </Space>
        </Layout.Header>
        <Layout.Content className="app-content"><Outlet /></Layout.Content>
      </Layout>
    </Layout>
  )
}
