import { BankOutlined, DollarCircleOutlined, FileDoneOutlined, WalletOutlined } from '@ant-design/icons'
import { Alert, Avatar, Button, Card, Col, Empty, List, Row, Space, Spin, Statistic, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import type { BankAccount, BankTransaction } from '../types/financial'

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

function amountOf(transaction: BankTransaction) {
  return Math.abs(Number(transaction.amount || 0))
}

export default function DashboardPage() {
  const [accounts, setAccounts] = useState<BankAccount[]>([])
  const [transactions, setTransactions] = useState<BankTransaction[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      api.get<BankAccount[]>('/accounts/'),
      api.get<BankTransaction[]>('/transactions/'),
    ]).then(([accountsResponse, transactionsResponse]) => {
      setAccounts(accountsResponse.data)
      setTransactions(transactionsResponse.data)
    }).catch(() => {
      setError('Não foi possível carregar os dados financeiros.')
    }).finally(() => setLoading(false))
  }, [])

  const consolidatedBalance = accounts.reduce((total, account) => total + Number(account.balance || 0), 0)
  const today = new Date()
  const startOfThisMonth = new Date(today.getFullYear(), today.getMonth(), 1)
  const currentMonthTransactions = transactions.filter((transaction) => {
    const date = new Date(transaction.date)
    return date >= startOfThisMonth && date <= today
  })
  const monthlyIncome = currentMonthTransactions.filter((transaction) => transaction.type === 'CREDIT').reduce((total, transaction) => total + amountOf(transaction), 0)
  const monthlyExpenses = currentMonthTransactions.filter((transaction) => transaction.type === 'DEBIT').reduce((total, transaction) => total + amountOf(transaction), 0)
  const savingsRate = monthlyIncome ? ((monthlyIncome - monthlyExpenses) / monthlyIncome) * 100 : null

  const recentTransactions = [...transactions]
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, 5)

  return (
    <main className="page-container dashboard-page">
      <div className="dashboard-heading">
        <div>
          <Typography.Text type="secondary">Visão geral</Typography.Text>
          <Typography.Title level={2}>Resumo financeiro</Typography.Title>
        </div>
      </div>
      {loading ? (
        <div className="page-loading"><Spin size="large" tip="Carregando dados financeiros..." /></div>
      ) : error ? (
        <Alert type="error" showIcon message={error} />
      ) : (
        <>
          <Row gutter={[16, 16]} className="dashboard-metrics">
            <Col xs={24} sm={12} xl={6}><Card className="dashboard-metric"><Statistic title="Saldo total" value={currency.format(consolidatedBalance)} prefix={<WalletOutlined />} /><Typography.Text type="secondary">{accounts.length ? `${accounts.length} conta(s) vinculada(s)` : 'Nenhuma conta conectada'}</Typography.Text></Card></Col>
            <Col xs={24} sm={12} xl={6}><Card className="dashboard-metric"><Statistic title="Entradas neste mês" value={currency.format(monthlyIncome)} prefix={<DollarCircleOutlined />} /><Typography.Text type="secondary">Créditos registrados no mês</Typography.Text></Card></Col>
            <Col xs={24} sm={12} xl={6}><Card className="dashboard-metric"><Statistic title="Gastos neste mês" value={currency.format(monthlyExpenses)} prefix={<FileDoneOutlined />} /><Typography.Text type="secondary">Débitos registrados no mês</Typography.Text></Card></Col>
            <Col xs={24} sm={12} xl={6}><Card className="dashboard-metric"><Statistic title="Taxa de economia" value={savingsRate === null ? '—' : `${savingsRate.toFixed(0)}%`} prefix={<WalletOutlined />} /><Typography.Text type="secondary">Entradas menos gastos do mês</Typography.Text></Card></Col>
          </Row>
          <Row gutter={[16, 16]} className="dashboard-lists-row">
            <Col xs={24} lg={14}>
              <Card className="dashboard-panel" title="Movimentações recentes" extra={<Link to="/gastos">Ver gastos</Link>}>
                {recentTransactions.length ? <List dataSource={recentTransactions} renderItem={(transaction) => <List.Item extra={<Typography.Text strong type={transaction.type === 'CREDIT' ? 'success' : 'danger'}>{transaction.type === 'CREDIT' ? '+' : '-'}{currency.format(amountOf(transaction))}</Typography.Text>}><List.Item.Meta avatar={<Avatar icon={<BankOutlined />} />} title={transaction.description} description={<Space split="·"><span>{transaction.category || 'Sem categoria'}</span><span>{new Date(transaction.date).toLocaleDateString('pt-BR')}</span></Space>} /></List.Item>} /> : <div className="empty-state"><Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Nenhuma movimentação disponível" /><Typography.Paragraph type="secondary">Conecte uma conta para importar movimentações.</Typography.Paragraph><Button type="primary" icon={<BankOutlined />}><Link to="/contas">Conectar conta</Link></Button></div>}
              </Card>
            </Col>
            <Col xs={24} lg={10}>
              <Card className="dashboard-panel" title="Contas conectadas" extra={<Link to="/contas">Gerenciar</Link>}>
                {accounts.length ? <List dataSource={accounts.slice(0, 5)} renderItem={(account) => <List.Item extra={<Typography.Text strong>{currency.format(Number(account.balance || 0))}</Typography.Text>}><List.Item.Meta avatar={<Avatar icon={<BankOutlined />} />} title={account.name || account.marketing_name || 'Conta bancária'} description={account.subtype || 'Conta conectada'} /></List.Item>} /> : <div className="empty-state"><Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Nenhuma conta conectada" /><Button type="primary" icon={<BankOutlined />}><Link to="/contas">Conectar conta</Link></Button></div>}
              </Card>
            </Col>
          </Row>
        </>
      )}
    </main>
  )
}
