import { Outlet, Link } from 'react-router-dom'
import { Col, Layout, Row, Typography } from 'antd'

export default function AuthLayout() {
  return (
    <Layout className="auth-layout">
      <Row>
        <Col xs={0} lg={12}>
          <section className="auth-brand-panel">
            <Link to="/" className="auth-brand-link"><Typography.Title level={4} style={{ color: 'white', margin: 0 }}>Finance Manager</Typography.Title></Link>
            <div>
              <Typography.Text style={{ color: '#b8d8ca', textTransform: 'uppercase' }}>Sua vida financeira, organizada</Typography.Text>
              <Typography.Title level={1} style={{ color: 'white', maxWidth: 480, marginTop: 16 }}>Uma visão clara para decidir melhor.</Typography.Title>
            </div>
            <Typography.Text style={{ color: '#d8e9e1' }}>Plataforma em fase fundacional</Typography.Text>
          </section>
        </Col>
        <Col xs={24} lg={12}>
          <section className="auth-form-panel"><Outlet /></section>
        </Col>
      </Row>
    </Layout>
  )
}
