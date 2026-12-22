import { Layout } from 'antd'
import { Link, Outlet } from 'react-router-dom'

export default function AuthLayout() {
  return (
    <Layout className="auth-layout">
      <section className="auth-brand-panel">
        <Link to="/" className="auth-brand-link">Finance Manager</Link>
        <div>
          <h1>Uma visão clara para decidir melhor.</h1>
          <p>Sua vida financeira, organizada.</p>
        </div>
        <span>Plataforma em fase fundacional</span>
      </section>
      <div className="auth-mobile-brand">Finance Manager</div>
      <main className="auth-form-panel"><Outlet /></main>
    </Layout>
  )
}
