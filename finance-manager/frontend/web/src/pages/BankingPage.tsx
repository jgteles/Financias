import { BankOutlined, DeleteOutlined, DisconnectOutlined, LinkOutlined, ReloadOutlined } from '@ant-design/icons'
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
  const [modal, modalHolder] = Modal.useModal()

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

  const runAction = async (action: () => Promise<unknown>, success: string, failure: string) => {
    setActionLoading(true)
    setMessage('')
    try {
      await action()
      setMessage(success)
      await loadConnections()
    } catch {
      setMessage(failure)
    } finally {
      setActionLoading(false)
    }
  }

  const confirmDisconnect = (connection: BankingConnection) => {
    void modal.confirm({
      title: 'Desconectar conta?',
      content: `O acesso a ${connection.institution_name || 'esta instituição'} será encerrado e ela não será mais sincronizada. A conta continua nesta lista e os dados já importados ficam guardados, mas saem dos seus totais. Para voltar a sincronizar, será preciso conectar a conta de novo.`,
      okText: 'Desconectar',
      cancelText: 'Cancelar',
      onOk: () => runAction(
        () => api.post(`/banking/connections/${connection.id}/disconnect/`),
        'Conta desconectada.', 'Não foi possível desconectar a conta.',
      ),
    })
  }

  const confirmRemove = (connection: BankingConnection) => {
    void modal.confirm({
      title: 'Remover conta?',
      content: `${connection.institution_name || 'Esta instituição'} sairá desta lista, e as transações, os investimentos e os extratos da B3 importados nela serão apagados. Isso não pode ser desfeito.`,
      okText: 'Remover e apagar dados',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: () => runAction(
        () => api.delete(`/banking/connections/${connection.id}/`),
        'Conta removida.', 'Não foi possível remover a conta.',
      ),
    })
  }

  return (
    <main className="page-container">
      {modalHolder}
      <div className="page-heading page-heading-row">
        <div>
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

      {message && <Alert className="page-alert" type="info" showIcon closable={{ onClose: () => setMessage('') }} title={message} />}

      {loading ? (
        <div className="page-loading"><Spin size="large" description="Carregando contas…"><div /></Spin></div>
      ) : connections.length === 0 ? (
        <Card><Empty description="Nenhuma conta conectada"><Typography.Paragraph type="secondary">Use o ambiente sandbox da Pluggy para testar a conexão. Nenhum dado bancário real é importado nesta etapa.</Typography.Paragraph></Empty></Card>
      ) : (
        <Row gutter={[16, 16]}>
          {connections.map((connection) => (
            <Col key={connection.id} xs={24} md={12}>
              <Card>
                <div className="bank-account">
                  <span className="bank-account-icon"><BankOutlined /></span>
                  <div>
                    <Typography.Title level={5}>{connection.institution_name || 'Instituição'}</Typography.Title>
                    <Tag color={statusColors[connection.status]}>{statusLabels[connection.status]}</Tag>
                  </div>
                </div>
                <Typography.Paragraph className="bank-sync-time" type="secondary">
                  Última sincronização: {connection.last_sync_at ? new Date(connection.last_sync_at).toLocaleString('pt-BR') : 'Ainda não realizada'}
                </Typography.Paragraph>
                <Space wrap>
                  {connection.status !== 'disconnected' && (
                    <>
                      <Button icon={<ReloadOutlined />} onClick={() => void syncConnection(connection)} loading={actionLoading}>Sincronizar</Button>
                      <Button icon={<DisconnectOutlined />} onClick={() => confirmDisconnect(connection)} disabled={actionLoading}>Desconectar</Button>
                    </>
                  )}
                  <Button danger icon={<DeleteOutlined />} onClick={() => confirmRemove(connection)} disabled={actionLoading}>Remover</Button>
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
          theme="dark"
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
