import { BankOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Col, Empty, Row, Spin, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import { transactionCategory } from '../utils/categories'
import type { BankAccount, BankTransaction } from '../types/financial'

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

const accountTypes: Record<string, string> = {
  CHECKING_ACCOUNT: 'Conta corrente',
  SAVINGS_ACCOUNT: 'Poupança',
  CREDIT_CARD: 'Cartão de crédito',
}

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
    return date >= startOfThisMonth && date <= today && !transaction.is_internal_transfer
  })
  const monthlyIncome = currentMonthTransactions.filter((transaction) => transaction.type === 'CREDIT').reduce((total, transaction) => total + amountOf(transaction), 0)
  const monthlyExpenses = currentMonthTransactions.filter((transaction) => transaction.type === 'DEBIT').reduce((total, transaction) => total + amountOf(transaction), 0)
  const monthlyBalance = monthlyIncome - monthlyExpenses
  const largestFlow = Math.max(monthlyIncome, monthlyExpenses) || 1

  const recentTransactions = [...transactions]
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, 5)

  return (
    <main className="page-container">
      <div className="page-heading"><Typography.Title level={2}>Visão geral</Typography.Title></div>
      {loading ? (
        <div className="page-loading"><Spin size="large" description="Carregando dados financeiros…"><div /></Spin></div>
      ) : error ? (
        <Alert type="error" showIcon title={error} />
      ) : (
        <>
          <section className="overview" aria-label="Resumo financeiro">
            <div className="overview-balance">
              <span>Saldo total</span>
              <strong>{currency.format(consolidatedBalance)}</strong>
              <span>{accounts.length ? `Em ${accounts.length} ${accounts.length === 1 ? 'conta vinculada' : 'contas vinculadas'}` : 'Nenhuma conta conectada'}</span>
            </div>
            <div className="overview-month">
              <h3>Neste mês</h3>
              {([['entradas', 'Entradas', monthlyIncome], ['gastos', 'Gastos', monthlyExpenses]] as const).map(([key, label, value]) => (
                <div className="overview-flow" key={key}>
                  <span>{label}</span>
                  <strong>{currency.format(value)}</strong>
                  <span className="flow-bar" aria-hidden="true">{value > 0 && <span className={`is-${key}`} style={{ width: `${(value / largestFlow) * 100}%` }} />}</span>
                </div>
              ))}
              <p className="overview-result">
                {monthlyBalance < 0
                  ? `Você gastou ${currency.format(-monthlyBalance)} a mais do que entrou.`
                  : monthlyIncome > 0 ? `Sobraram ${currency.format(monthlyBalance)}, ${((monthlyBalance / monthlyIncome) * 100).toFixed(0)}% do que entrou.` : 'Ainda não há movimentações neste mês.'}
              </p>
              <p className="overview-note">Sem transferências entre contas cadastradas.</p>
            </div>
          </section>

          <Row gutter={[16, 16]} className="dashboard-lists-row">
            <Col xs={24} lg={14}>
              <Card className="dashboard-panel" title="Movimentações recentes" extra={<Link to="/gastos">Ver gastos</Link>}>
                {recentTransactions.length ? (
                  <ul className="row-list">
                    {recentTransactions.map((transaction) => (
                      <li key={transaction.id}>
                        <div>
                          <span title={transaction.description}>{transaction.description || 'Sem descrição'}</span>
                          <small>{transactionCategory(transaction)}, {new Date(transaction.date).toLocaleDateString('pt-BR')}</small>
                        </div>
                        <strong className={transaction.type === 'CREDIT' ? 'is-income' : undefined}>{transaction.type === 'CREDIT' ? '+ ' : '− '}{currency.format(amountOf(transaction))}</strong>
                      </li>
                    ))}
                  </ul>
                ) : <div className="empty-state"><Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Nenhuma movimentação disponível" /><Typography.Paragraph type="secondary">Conecte uma conta para importar movimentações.</Typography.Paragraph><Link to="/contas"><Button type="primary" icon={<BankOutlined />}>Conectar conta</Button></Link></div>}
              </Card>
            </Col>
            <Col xs={24} lg={10}>
              <Card className="dashboard-panel" title="Contas conectadas" extra={<Link to="/contas">Gerenciar</Link>}>
                {accounts.length ? (
                  <ul className="row-list">
                    {accounts.slice(0, 5).map((account) => (
                      <li key={account.id}>
                        <div>
                          <span>{account.name || account.marketing_name || 'Conta bancária'}</span>
                          <small>{accountTypes[account.subtype] || account.subtype || 'Conta conectada'}</small>
                        </div>
                        <strong>{currency.format(Number(account.balance || 0))}</strong>
                      </li>
                    ))}
                  </ul>
                ) : <div className="empty-state"><Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Nenhuma conta conectada" /><Link to="/contas"><Button type="primary" icon={<BankOutlined />}>Conectar conta</Button></Link></div>}
              </Card>
            </Col>
          </Row>
        </>
      )}
    </main>
  )
}
