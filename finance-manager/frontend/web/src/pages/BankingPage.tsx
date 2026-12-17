import { BankOutlined, DeleteOutlined, LinkOutlined, ReloadOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Col, Empty, Modal, Row, Space, Spin, Tag, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { PluggyConnect } from 'react-pluggy-connect'
import api from '../services/api'
import type { BankingConnection } from '../types/banking'

const statusLabels: Record<BankingConnection['status'], string> = {
  pending: 'Aguardando autorização',
  connected: 'Conectada',
  updating: 'Sincronizando',
  login_error: 'Falha de login',
  outdated: 'Consentimento vencido',
  disconnected: 'Desconectada',
}

const statusColors: Record<BankingConnection['status'], string> = {
  pending: 'processing',
  connected: 'success',
  updating: 'processing',
  login_error: 'error',
  outdated: 'warning',
  disconnected: 'default',
}

export default function BankingPage() {
  const [connections, setConnections] = useState<BankingConnection[]>([])
  const [connectToken, setConnectToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [message, setMessage] = useState('')

  const loadConnections = async () => {
    setLoading(true)
    try {
      const response = await api.get<BankingConnection[]>('/banking/connections/')
      setConnections(response.data)
    } catch {
      setMessage('Não foi possível carregar suas contas.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadConnections()
  }, [])

  const openPluggy = async () => {
    setActionLoading(true)
    setMessage('')
    try {
      const response = await api.post<{ connect_token: string }>('/banking/connect-token/')
      setConnectToken(response.data.connect_token)
    } catch (error: unknown) {
      const response = error as { response?: { data?: { detail?: string } } }
      setMessage(response.response?.data?.detail || 'Não foi possível iniciar a conexão.')
    } finally {
      setActionLoading(false)
    }
  }

  const syncConnection = async (connection: BankingConnection) => {
    setActionLoading(true)
    setMessage('')
    try {
      await api.post(`/banking/connections/${connection.id}/sync/`)
      setMessage('Sincronização iniciada.')
      await loadConnections()
    } catch {
      setMessage('Não foi possível iniciar a sincronização.')
    } finally {
      setActionLoading(false)
    }
  }

  const disconnect = async (connection: BankingConnection) => {
    setActionLoading(true)
    setMessage('')
    try {
      await api.delete(`/banking/connections/${connection.id}/`)
      setConnections((current) => current.filter((item) => item.id !== connection.id))
      setMessage('Conta desconectada.')
    } catch {
      setMessage('Não foi possível desconectar a conta.')
    } finally {
      setActionLoading(false)
    }
  }

  const confirmDisconnect = (connection: BankingConnection) => {
    Modal.confirm({
      title: 'Desconectar conta bancária?',
      content: `A conexão com ${connection.institution_name || 'esta instituição'} será removida.`,
      okText: 'Desconectar',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: () => disconnect(connection),
    })
  }

  return (
    <main className="page-container">
      <div className="page-heading page-heading-row">
        <div>
          <Typography.Text type="secondary">Integração bancária</Typography.Text>
          <Typography.Title level={2}>Contas conectadas</Typography.Title>
        </div>
        <Button
          type="primary"
          icon={<LinkOutlined />}
          onClick={() => void openPluggy()}
          disabled={actionLoading}
        >
          Conectar conta
        </Button>
      </div>

      {message && <Alert className="page-alert" type="info" showIcon closable message={message} onClose={() => setMessage('')} />}

      {loading ? (
        <div className="page-loading"><Spin size="large" tip="Carregando contas..." /></div>
      ) : connections.length === 0 ? (
        <Card><Empty description="Nenhuma conta conectada"><Typography.Paragraph type="secondary">Use o ambiente sandbox da Pluggy para testar a conexão. Nenhum dado bancário real é importado nesta etapa.</Typography.Paragraph></Empty></Card>
      ) : (
        <Row gutter={[16, 16]}>
          {connections.map((connection) => (
            <Col key={connection.id} xs={24} md={12}>
              <Card>
                <Space align="start" size="middle">
                  <BankOutlined className="bank-account-icon" />
                  <div>
                    <Typography.Title level={5}>{connection.institution_name || 'Instituição'}</Typography.Title>
                    <Tag color={statusColors[connection.status]}>{statusLabels[connection.status]}</Tag>
                  </div>
                </Space>
                <Typography.Paragraph className="bank-sync-time" type="secondary">
                  Última sincronização: {connection.last_sync_at ? new Date(connection.last_sync_at).toLocaleString('pt-BR') : 'Ainda não realizada'}
                </Typography.Paragraph>
                <Space className="bank-actions">
                  <Button icon={<ReloadOutlined />} onClick={() => void syncConnection(connection)} loading={actionLoading}>Sincronizar</Button>
                  <Button aria-label="Desconectar conta" title="Desconectar conta" danger icon={<DeleteOutlined />} onClick={() => confirmDisconnect(connection)} disabled={actionLoading} />
                </Space>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {connectToken && (
        <PluggyConnect
          connectToken={connectToken}
          includeSandbox
          language="pt"
          theme="light"
          onSuccess={async (data) => {
            try {
              await api.post('/banking/connections/complete/', {
                item_id: data.item.id,
                institution_name: data.item.connector?.name || '',
              })
              setMessage('Conta conectada com sucesso.')
              setConnectToken(null)
              await loadConnections()
            } catch {
              setMessage('A conta foi criada na Pluggy, mas não pôde ser registrada no sistema.')
            }
          }}
          onError={(error) => {
            setMessage(error.message || 'Falha ao conectar a conta.')
          }}
          onClose={() => setConnectToken(null)}
          onLoadError={(error) => setMessage(error.message)}
        />
      )}
    </main>
  )
}
