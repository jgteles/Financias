import { BarChartOutlined, BankOutlined, DollarCircleOutlined } from '@ant-design/icons'
import { Card, Col, DatePicker, Empty, List, Row, Select, Space, Spin, Statistic, Typography } from 'antd'
import dayjs from 'dayjs'
import { useEffect, useMemo, useState } from 'react'
import { Area, AreaChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import api from '../services/api'
import type { BankTransaction } from '../types/financial'

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const compactCurrency = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
const categoryColors = ['#173f35', '#1d5a48', '#5f8c7d', '#a8c7ba', '#d96c55', '#dcebe5']

function dateInputValue(date: Date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

function formatDateRange(start: string, end: string) {
  const format = (value: string) => {
    const [year, month, day] = value.split('-').map(Number)
    return new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(year, month - 1, day))
  }
  return `${format(start)} a ${format(end)}`
}

export default function SpendingPage() {
  const [transactions, setTransactions] = useState<BankTransaction[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const today = new Date()
  const monthStart = new Date(today.getFullYear(), today.getMonth(), 1)
  const quarterStart = new Date(today)
  quarterStart.setMonth(today.getMonth() - 2)
  quarterStart.setDate(1)
  const yearStart = new Date(today)
  yearStart.setFullYear(today.getFullYear() - 1)
  yearStart.setDate(today.getDate())

  const [period, setPeriod] = useState<'mensal' | 'trimestral' | 'anual' | 'personalizado'>('mensal')
  const [startDate, setStartDate] = useState(dateInputValue(monthStart))
  const [endDate, setEndDate] = useState(dateInputValue(today))

  useEffect(() => {
    if (period === 'mensal') {
      setStartDate(dateInputValue(monthStart))
      setEndDate(dateInputValue(today))
    } else if (period === 'trimestral') {
      setStartDate(dateInputValue(quarterStart))
      setEndDate(dateInputValue(today))
    } else if (period === 'anual') {
      setStartDate(dateInputValue(yearStart))
      setEndDate(dateInputValue(today))
    }
  }, [period])

  useEffect(() => {
    api.get<BankTransaction[]>('/transactions/')
      .then((response) => setTransactions(response.data))
      .catch(() => setError('Não foi possível carregar suas movimentações.'))
      .finally(() => setLoading(false))
  }, [])

  const periodTransactions = useMemo(() =>
    transactions.filter((transaction) => {
      const date = new Date(transaction.date)
      const transactionKey = dateInputValue(date)
      return transactionKey >= startDate && transactionKey <= endDate
    }),
  [transactions, startDate, endDate])

  const periodExpenses = useMemo(() =>
    periodTransactions.filter((transaction) => transaction.type === 'DEBIT'),
  [periodTransactions])

  const total = periodExpenses.reduce((sum, transaction) => sum + Math.abs(Number(transaction.amount || 0)), 0)
  const totalIncome = periodTransactions.filter((transaction) => transaction.type === 'CREDIT').reduce((sum, transaction) => sum + Math.abs(Number(transaction.amount || 0)), 0)

  const cashFlow = useMemo(() => {
    const [startYear, startMonth] = startDate.split('-').map(Number)
    const [endYear, endMonth] = endDate.split('-').map(Number)
    const firstMonth = new Date(startYear, startMonth - 1, 1)
    const monthCount = (endYear - startYear) * 12 + endMonth - startMonth + 1

    return Array.from({ length: monthCount }, (_, index) => {
      const month = new Date(firstMonth.getFullYear(), firstMonth.getMonth() + index, 1)
      const monthTransactions = periodTransactions.filter((transaction) => {
        const date = new Date(transaction.date)
        return date.getFullYear() === month.getFullYear() && date.getMonth() === month.getMonth()
      })
      const label = new Intl.DateTimeFormat('pt-BR', { month: 'short' }).format(month).replace('.', '')
      return {
        period: `${label}/${String(month.getFullYear()).slice(-2)}`,
        entradas: monthTransactions.filter((transaction) => transaction.type === 'CREDIT').reduce((sum, transaction) => sum + Math.abs(Number(transaction.amount || 0)), 0),
        gastos: monthTransactions.filter((transaction) => transaction.type === 'DEBIT').reduce((sum, transaction) => sum + Math.abs(Number(transaction.amount || 0)), 0),
      }
    })
  }, [periodTransactions, startDate, endDate])

  const categories = useMemo(() => {
    const totals = new Map<string, number>()
    periodExpenses.forEach((transaction) => {
      const category = transaction.category?.trim() || 'Sem categoria'
      totals.set(category, (totals.get(category) || 0) + Math.abs(Number(transaction.amount || 0)))
    })
    return [...totals.entries()].map(([name, amount]) => ({
      name,
      amount,
      percentage: total ? (amount / total) * 100 : 0,
    })).sort((a, b) => b.amount - a.amount)
  }, [periodExpenses, total])

  const largestExpenses = [...periodExpenses]
    .sort((a, b) => Math.abs(Number(b.amount || 0)) - Math.abs(Number(a.amount || 0)))
    .slice(0, 8)

  return (
    <main className="page-container">
      <div className="page-heading page-heading-row">
        <div>
          <Typography.Text type="secondary">Análise financeira</Typography.Text>
          <Typography.Title level={2}>Para onde foi seu dinheiro</Typography.Title>
        </div>
        <Space wrap align="end">
          <label className="period-control">Período<Select
            value={period}
            onChange={(value) => setPeriod(value)}
            options={[
              { value: 'mensal', label: 'Mensal' },
              { value: 'trimestral', label: 'Trimestral' },
              { value: 'anual', label: 'Anual' },
              { value: 'personalizado', label: 'Personalizado' },
            ]}
          /></label>
          {period === 'personalizado' && (
            <>
              <label className="period-control">De<DatePicker value={dayjs(startDate)} format="DD/MM/YYYY" disabledDate={(date) => date.isAfter(dayjs(endDate), 'day')} onChange={(date) => date && setStartDate(date.format('YYYY-MM-DD'))} /></label>
              <label className="period-control">Até<DatePicker value={dayjs(endDate)} format="DD/MM/YYYY" disabledDate={(date) => date.isBefore(dayjs(startDate), 'day')} onChange={(date) => date && setEndDate(date.format('YYYY-MM-DD'))} /></label>
            </>
          )}
        </Space>
      </div>

      {loading ? (
        <div className="page-loading"><Spin size="large" tip="Carregando gastos..." /></div>
      ) : error ? (
        <Card><Empty description={error} /></Card>
      ) : (
        <>
          <Row gutter={[16, 16]}>
            <Col xs={24} md={12}><Card><Statistic title="Total gasto no período" value={total} precision={2} prefix={<BarChartOutlined />} formatter={(value) => currency.format(Number(value))} /><Typography.Text type="secondary">{periodExpenses.length} movimentação(ões) de saída · {formatDateRange(startDate, endDate)}</Typography.Text></Card></Col>
            <Col xs={24} md={12}><Card><Statistic title="Entradas no período" value={totalIncome} precision={2} prefix={<DollarCircleOutlined />} formatter={(value) => currency.format(Number(value))} /><Typography.Text type="secondary">Créditos registrados no período selecionado</Typography.Text></Card></Col>
          </Row>

          <Row gutter={[16, 16]} className="finance-chart-row">
            <Col xs={24} lg={16}>
              <Card className="finance-panel" title={<div><Typography.Text strong>Fluxo de caixa</Typography.Text><Typography.Text className="finance-panel-subtitle" type="secondary">Entradas e gastos por mês no período selecionado</Typography.Text></div>}>
                <div className="cash-flow-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={cashFlow} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                      <defs>
                        <linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#1d5a48" stopOpacity={0.28} /><stop offset="100%" stopColor="#1d5a48" stopOpacity={0.02} /></linearGradient>
                        <linearGradient id="expenseFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#d96c55" stopOpacity={0.2} /><stop offset="100%" stopColor="#d96c55" stopOpacity={0.02} /></linearGradient>
                      </defs>
                      <CartesianGrid vertical={false} stroke="#e8ece9" />
                      <XAxis dataKey="period" axisLine={false} tickLine={false} tick={{ fill: '#7b8982', fontSize: 11 }} dy={8} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fill: '#7b8982', fontSize: 11 }} tickFormatter={(value: number) => compactCurrency.format(value)} width={52} />
                      <Tooltip formatter={(value) => currency.format(Number(value))} contentStyle={{ borderRadius: 4, borderColor: '#dce4df', fontFamily: 'Manrope, sans-serif' }} />
                      <Legend verticalAlign="top" align="right" iconType="circle" wrapperStyle={{ fontSize: 12, paddingBottom: 8 }} />
                      <Area type="monotone" dataKey="entradas" name="Entradas" stroke="#1d5a48" strokeWidth={2.5} fill="url(#incomeFill)" activeDot={{ r: 5 }} />
                      <Area type="monotone" dataKey="gastos" name="Gastos" stroke="#d96c55" strokeWidth={2.5} fill="url(#expenseFill)" activeDot={{ r: 5 }} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </Col>
            <Col xs={24} lg={8}>
              <Card className="finance-panel" title={<div><Typography.Text strong>Gastos por categoria</Typography.Text><Typography.Text className="finance-panel-subtitle" type="secondary">Distribuição no período</Typography.Text></div>}>
                {categories.length ? (
                  <>
                    <div className="category-chart-wrap">
                      <ResponsiveContainer width="100%" height={220}>
                        <PieChart>
                          <Pie data={categories} dataKey="amount" nameKey="name" innerRadius="66%" outerRadius="88%" paddingAngle={3} stroke="none">
                            {categories.map((category, index) => <Cell key={category.name} fill={categoryColors[index % categoryColors.length]} />)}
                          </Pie>
                          <Tooltip formatter={(value) => currency.format(Number(value))} contentStyle={{ borderRadius: 4, borderColor: '#dce4df', fontFamily: 'Manrope, sans-serif' }} />
                        </PieChart>
                      </ResponsiveContainer>
                      <div className="category-chart-center"><Typography.Text type="secondary">Total gasto</Typography.Text><Typography.Text strong>{currency.format(total)}</Typography.Text></div>
                    </div>
                    <div className="category-legend">
                      {categories.slice(0, 5).map((category, index) => <div className="category-legend-row" key={category.name}><span className="category-dot" style={{ backgroundColor: categoryColors[index % categoryColors.length] }} /><Typography.Text ellipsis>{category.name}</Typography.Text><Typography.Text>{Math.round(category.percentage)}%</Typography.Text><Typography.Text strong>{currency.format(category.amount)}</Typography.Text></div>)}
                    </div>
                  </>
                ) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Sem gastos neste período" />}
              </Card>
            </Col>
          </Row>
          <Card className="section-card" title="Maiores despesas">
            {largestExpenses.length ? <List dataSource={largestExpenses} renderItem={(transaction) => <List.Item extra={<Typography.Text strong type="danger">- {currency.format(Math.abs(Number(transaction.amount || 0)))}</Typography.Text>}><List.Item.Meta avatar={<BankOutlined />} title={transaction.description} description={new Date(transaction.date).toLocaleDateString('pt-BR')} /></List.Item>} /> : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Nenhuma despesa neste período" />}
          </Card>
        </>
      )}
    </main>
  )
}
