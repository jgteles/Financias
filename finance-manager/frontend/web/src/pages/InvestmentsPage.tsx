import { BankOutlined, ReloadOutlined, UploadOutlined } from '@ant-design/icons'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Card, Col, Empty, Row, Segmented, Select, Space, Spin, Statistic, Table, Tag, Typography } from 'antd'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import B3ImportModal from '../components/B3ImportModal'
import api from '../services/api'
import type { AssetClass, Investment, InvestmentSummary, Method, Period, PortfolioSnapshot, Profitability } from '../types/investments'

const compact = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
const percentFormat = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const quantityFormat = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 6 })

// Verde da marca e azul: par validado para daltonismo e contraste sobre branco.
const PRIMARY = '#27805b'
const SECONDARY = '#3f78c9'
const UNAVAILABLE = 'Indisponível'

const periods: { value: Period; label: string }[] = [
  { value: 'month', label: 'Mês' },
  { value: 'year', label: 'Ano' },
  { value: '12m', label: '12 meses' },
  { value: 'total', label: 'Histórico completo' },
]

const typeLabels: Record<string, string> = {
  MUTUAL_FUND: 'Fundos',
  SECURITY: 'Previdência',
  EQUITY: 'Ações e FIIs',
  COE: 'COE',
  FIXED_INCOME: 'Renda fixa',
  ETF: 'ETF',
  OTHER: 'Outros',
}

// Mesmo agrupamento de ASSET_CLASSES no backend.
const assetClasses: { value: AssetClass; label: string; types: string[] }[] = [
  { value: 'variable_income', label: 'Renda variável', types: ['EQUITY', 'ETF'] },
  { value: 'fixed_income', label: 'Renda fixa', types: ['FIXED_INCOME'] },
  { value: 'funds', label: 'Fundos', types: ['MUTUAL_FUND'] },
  { value: 'retirement', label: 'Previdência', types: ['SECURITY'] },
  { value: 'coe', label: 'COE', types: ['COE'] },
  { value: 'other', label: 'Outros', types: ['OTHER', ''] },
]
const typeLabel = (type: string) => typeLabels[type] || type || 'Outros'

function money(value: string | number | null | undefined, currency = 'BRL') {
  if (value === null || value === undefined) return UNAVAILABLE
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency }).format(Number(value))
}
const percent = (value: string | number | null | undefined) =>
  value === null || value === undefined ? UNAVAILABLE : `${percentFormat.format(Number(value))}%`

// Datas sem hora: montar pelo texto evita que o fuso do navegador mude o dia.
const dateLabel = (value: string | null | undefined) => (value ? value.split('-').reverse().join('/') : '—')
const shortDate = (value: string) => value.split('-').reverse().slice(0, 2).join('/')
const tone = (value: string | null | undefined) =>
  value === null || value === undefined || Number(value) === 0 ? undefined : Number(value) > 0 ? 'success' : 'danger'

const tooltipStyle = { borderRadius: 4, borderColor: '#dce4df', fontFamily: 'Manrope, sans-serif' }
const tick = { fill: '#53615b', fontSize: 11 }

function Metric({ title, value, note }: { title: string; value: string; note: string }) {
  return (
    <Card className="dashboard-metric">
      <Statistic title={title} value={value} />
      <Typography.Text type="secondary">{note}</Typography.Text>
    </Card>
  )
}

function methodNote(method: Method, fallback: string) {
  if (!method.available) return method.message || UNAVAILABLE
  return method.start_date ? `${fallback} · desde ${dateLabel(method.start_date)}` : fallback
}

function PanelTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return <div><Typography.Text strong>{title}</Typography.Text><Typography.Text className="finance-panel-subtitle" type="secondary">{subtitle}</Typography.Text></div>
}

function NoData({ text }: { text: string }) {
  return <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={text} />
}

export default function InvestmentsPage() {
  const queryClient = useQueryClient()
  const [period, setPeriod] = useState<Period>('total')
  const [assetClass, setAssetClass] = useState<AssetClass | null>(null)
  const [investmentId, setInvestmentId] = useState<number | null>(null)
  const [institution, setInstitution] = useState<string | null>(null)
  const [type, setType] = useState<string | null>(null)
  const [importing, setImporting] = useState(false)

  const params = { period, ...(investmentId ? { investment_id: investmentId } : assetClass ? { asset_class: assetClass } : {}) }
  const get = <T,>(path: string, query?: object) => api.get<T>(`/investments/${path}`, { params: query }).then((response) => response.data)
  const list = useQuery({ queryKey: ['investments', 'list'], queryFn: () => get<Investment[]>('') })
  const summary = useQuery({
    queryKey: ['investments', 'summary'],
    queryFn: () => get<InvestmentSummary>('summary/'),
    // Acompanha a sincronização em andamento e para quando ela termina.
    refetchInterval: (query) => (query.state.data?.sync.some((item) => item.status === 'syncing') ? 4000 : false),
  })
  const lastSync = summary.data?.last_synced_at
  const profitability = useQuery({
    queryKey: ['investments', 'profitability', params, lastSync],
    queryFn: () => get<Profitability>('profitability/', params),
  })
  const snapshots = useQuery({
    queryKey: ['investments', 'snapshots', params, lastSync],
    queryFn: () => get<PortfolioSnapshot[]>('snapshots/', params),
  })
  const sync = useMutation({
    mutationFn: () => api.post('/investments/sync/', {}),
    onSuccess: () => { window.setTimeout(() => void queryClient.invalidateQueries({ queryKey: ['investments'] }), 1500) },
  })

  const investments = useMemo(() => list.data ?? [], [list.data])
  const selectedClass = assetClasses.find((item) => item.value === assetClass)
  const inClass = selectedClass ? investments.filter((item) => selectedClass.types.includes(item.type)) : investments
  const institutions = [...new Set(inClass.map((item) => item.institution_name).filter(Boolean))]
  const types = [...new Set(inClass.map((item) => item.type))]
  const rows = inClass.filter((item) =>
    (!institution || item.institution_name === institution) && (!type || item.type === type))

  const data = profitability.data
  const equity = (snapshots.data ?? []).map((item) => ({
    date: item.snapshot_date,
    patrimonio: Number(item.total_balance),
    investido: item.invested_amount === null ? null : Number(item.invested_amount),
  }))
  const returns = useMemo(() => {
    const byDate = new Map<string, { date: string; simples?: number; twr?: number }>()
    snapshots.data?.forEach((item) => {
      if (item.simple_return !== null) byDate.set(item.snapshot_date, { date: item.snapshot_date, simples: Number(item.simple_return) })
    })
    data?.methods.twr.series.forEach((item) => {
      byDate.set(item.date, { ...byDate.get(item.date), date: item.date, twr: Number(item.value) })
    })
    return [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date))
  }, [snapshots.data, data])

  const changeClass = (value?: AssetClass) => {
    setAssetClass(value ?? null)
    // Escolhas que podem não existir na nova classe.
    setInvestmentId(null)
    setInstitution(null)
    setType(null)
  }

  const heading = (
    <div className="page-heading page-heading-row">
      <div>
        <Typography.Text type="secondary">Carteira</Typography.Text>
        <Typography.Title level={2}>Investimentos</Typography.Title>
        <Typography.Text type="secondary">
          Última sincronização: {lastSync ? new Date(lastSync).toLocaleString('pt-BR') : 'ainda não realizada'}
          {data?.reference_date && ` · saldos de ${dateLabel(data.reference_date)}`}
        </Typography.Text>
      </div>
      <Space wrap>
        {investments.length > 0 && <Button icon={<UploadOutlined />} onClick={() => setImporting(true)}>Importar da B3</Button>}
        <Button type="primary" icon={<ReloadOutlined />} loading={sync.isPending} onClick={() => sync.mutate()}>Sincronizar</Button>
      </Space>
    </div>
  )

  const syncErrors = summary.data?.sync.filter((item) => item.status === 'error' || item.status === 'partial') ?? []
  const syncing = summary.data?.sync.some((item) => item.status === 'syncing')
  const alerts = (
    <>
      {sync.isError && <Alert className="page-alert" type="error" showIcon title="Não foi possível iniciar a sincronização. Verifique se há uma conta conectada." />}
      {(sync.isSuccess || syncing) && <Alert className="page-alert" type="info" showIcon title="Sincronização solicitada. Os dados aparecem aqui quando a importação terminar." />}
      {syncErrors.map((item) => (
        <Alert key={item.connection} className="page-alert" type={item.status === 'error' ? 'error' : 'warning'} showIcon title={`${item.institution_name || 'Instituição'}: ${item.error_message}`} />
      ))}
    </>
  )

  if (list.isPending || summary.isPending) {
    return <main className="page-container dashboard-page">{heading}<div className="page-loading"><Spin size="large" description="Carregando investimentos..."><div /></Spin></div></main>
  }
  if (list.isError || summary.isError) {
    return <main className="page-container dashboard-page">{heading}<Alert type="error" showIcon title="Não foi possível carregar seus investimentos." /></main>
  }
  if (!investments.length) {
    return (
      <main className="page-container dashboard-page">
        {heading}{alerts}
        <Card><div className="empty-state"><Empty description="Nenhum investimento sincronizado" /><Typography.Paragraph type="secondary">Conecte uma instituição com investimentos ou sincronize uma conta já conectada.</Typography.Paragraph><Link to="/contas"><Button icon={<BankOutlined />}>Gerenciar contas</Button></Link></div></Card>
      </main>
    )
  }

  const currency = data?.currency_code || 'BRL'
  const cash = (value: string | number | null | undefined) => money(value, currency)
  const comparison = data?.valuation_gain != null
    ? [{ name: 'Valorização', value: Number(data.valuation_gain) }, { name: 'Rendimentos', value: Number(data.income.total) }]
    : []
  const allocation = summary.data.allocation.map((item) => ({ name: typeLabel(item.type), value: Number(item.balance), share: `${percentFormat.format(Number(item.percentage))}%` }))

  return (
    <main className="page-container dashboard-page">
      {heading}{alerts}
      <B3ImportModal
        open={importing} onClose={() => setImporting(false)}
        connections={summary.data.sync.map((item) => ({ value: item.connection, label: item.institution_name || 'Instituição' }))}
      />
      <Space wrap className="investment-filters">
        <Segmented aria-label="Período" value={period} options={periods} onChange={(value) => setPeriod(value as Period)} />
        <Select
          aria-label="Classe de ativo"
          className="table-filter"
          allowClear
          placeholder="Todas as classes"
          value={assetClass}
          onChange={(value) => changeClass(value ?? undefined)}
          options={assetClasses.map(({ value, label, types: classTypes }) => ({
            value, label, disabled: !investments.some((item) => classTypes.includes(item.type)),
          }))}
        />
        <Select
          aria-label="Ativo analisado"
          className="investment-select"
          showSearch={{ optionFilterProp: 'label' }}
          allowClear
          placeholder={selectedClass ? `Tudo em ${selectedClass.label.toLowerCase()}` : 'Carteira inteira'}
          value={investmentId}
          onChange={(value) => setInvestmentId(value ?? null)}
          options={inClass.map((item) => ({ value: item.id, label: item.code ? `${item.name} (${item.code})` : item.name || 'Investimento' }))}
        />
      </Space>

      {profitability.isError ? (
        <Alert type="error" showIcon title="Não foi possível calcular a rentabilidade." />
      ) : !data ? (
        <div className="page-loading"><Spin size="large" /></div>
      ) : (
        <>
          {!data.data_quality.available && <Alert className="page-alert" type="warning" showIcon title={data.data_quality.message} />}
          {data.data_quality.warnings.length > 0 && (
            <Alert
              className="page-alert" type={data.data_quality.is_stale ? 'warning' : 'info'} showIcon
              title={data.data_quality.is_stale ? 'Dados desatualizados' : 'Sobre estes números'}
              description={<ul className="quality-list">{data.data_quality.warnings.map((item) => <li key={item.code}>{item.message}</li>)}</ul>}
            />
          )}
          <Row gutter={[16, 16]} className="dashboard-metrics">
            <Col xs={24} sm={12} xl={6}><Metric title="Rentabilidade simples" value={percent(data.methods.simple.value)} note={data.methods.simple.available ? `Com rendimentos em dinheiro: ${percent(data.methods.simple.value_with_income)}` : data.methods.simple.message || UNAVAILABLE} /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="Patrimônio atual" value={cash(data.current_balance)} note={`Capital líquido: ${cash(data.net_invested)}`} /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="TWR" value={percent(data.methods.twr.value)} note={methodNote(data.methods.twr, 'Desconta o efeito de aportes')} /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="XIRR (ao ano)" value={percent(data.methods.xirr.value)} note={methodNote(data.methods.xirr, 'Ponderada pelo dinheiro')} /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="Lucro total" value={cash(data.total_profit)} note="Valorização mais rendimentos no período" /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="Rendimentos recebidos" value={cash(data.income.total)} note={`Em dinheiro ${cash(data.income.received_in_cash)} · reinvestidos ${cash(data.income.reinvested)}`} /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="Lucro realizado" value={cash(data.realized_profit)} note="Vendas menos custo médio no período" /></Col>
            <Col xs={24} sm={12} xl={6}><Metric title="Ganho não realizado" value={cash(data.unrealized_profit)} note="Posição atual, desde a compra" /></Col>
          </Row>

          <Row gutter={[16, 16]} className="finance-chart-row">
            <Col xs={24} lg={12}>
              <Card className="finance-panel" title={<PanelTitle title="Evolução do patrimônio" subtitle="Snapshots diários" />}>
                {equity.length ? <div className="cash-flow-chart"><ResponsiveContainer width="100%" height="100%">
                  <LineChart data={equity} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="#e8ece9" />
                    <XAxis dataKey="date" tickFormatter={shortDate} axisLine={false} tickLine={false} tick={tick} minTickGap={32} dy={8} />
                    <YAxis domain={['auto', 'auto']} axisLine={false} tickLine={false} tick={tick} tickFormatter={(value: number) => compact.format(value)} width={56} />
                    <Tooltip labelFormatter={(value) => dateLabel(String(value))} formatter={(value) => cash(Number(value))} contentStyle={tooltipStyle} />
                    <Legend verticalAlign="top" align="right" iconType="plainline" wrapperStyle={{ fontSize: 12, paddingBottom: 8 }} formatter={(value) => <span className="chart-legend-text">{value}</span>} />
                    <Line type="linear" dataKey="patrimonio" name="Patrimônio" stroke={PRIMARY} strokeWidth={2} dot={equity.length < 2} activeDot={{ r: 5 }} />
                    <Line type="stepAfter" dataKey="investido" name="Capital investido" stroke={SECONDARY} strokeWidth={2} strokeDasharray="5 4" dot={false} />
                  </LineChart>
                </ResponsiveContainer></div> : <NoData text="Ainda não há snapshots neste período" />}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card className="finance-panel" title={<PanelTitle title="Rentabilidade ao longo do tempo" subtitle="Simples: desde o início · TWR: acumulado no período" />}>
                {returns.length ? <div className="cash-flow-chart"><ResponsiveContainer width="100%" height="100%">
                  <LineChart data={returns} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="#e8ece9" />
                    <ReferenceLine y={0} stroke="#a9b5af" />
                    <XAxis dataKey="date" tickFormatter={shortDate} axisLine={false} tickLine={false} tick={tick} minTickGap={32} dy={8} />
                    <YAxis axisLine={false} tickLine={false} tick={tick} tickFormatter={(value: number) => `${compact.format(value)}%`} width={56} />
                    <Tooltip labelFormatter={(value) => dateLabel(String(value))} formatter={(value) => percent(Number(value))} contentStyle={tooltipStyle} />
                    <Legend verticalAlign="top" align="right" iconType="plainline" wrapperStyle={{ fontSize: 12, paddingBottom: 8 }} formatter={(value) => <span className="chart-legend-text">{value}</span>} />
                    <Line type="linear" dataKey="simples" name="Simples" stroke={PRIMARY} strokeWidth={2} dot={returns.length < 2} connectNulls />
                    <Line type="linear" dataKey="twr" name="TWR" stroke={SECONDARY} strokeWidth={2} strokeDasharray="5 4" dot={returns.length < 2} connectNulls />
                  </LineChart>
                </ResponsiveContainer></div> : <NoData text="Ainda não há histórico para este gráfico" />}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card className="finance-panel" title={<PanelTitle title="Distribuição por classe de ativo" subtitle="Carteira inteira, saldo atual" />}>
                {allocation.length ? <ResponsiveContainer width="100%" height={Math.max(160, allocation.length * 44)}>
                  <BarChart data={allocation} layout="vertical" margin={{ top: 0, right: 64, left: 0, bottom: 0 }}>
                    <XAxis type="number" hide />
                    <YAxis type="category" dataKey="name" axisLine={false} tickLine={false} tick={tick} width={110} />
                    <Tooltip cursor={{ fill: '#f3f6f4' }} formatter={(value) => money(Number(value))} contentStyle={tooltipStyle} />
                    <Bar dataKey="value" name="Saldo" fill={PRIMARY} radius={[0, 4, 4, 0]} barSize={18}><LabelList dataKey="share" position="right" fill="#1d2623" fontSize={12} /></Bar>
                  </BarChart>
                </ResponsiveContainer> : <NoData text="Sem saldo para distribuir" />}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card className="finance-panel" title={<PanelTitle title="Valorização e rendimentos" subtitle="De onde veio o lucro do período" />}>
                {comparison.length ? <ResponsiveContainer width="100%" height={160}>
                  <BarChart data={comparison} layout="vertical" margin={{ top: 0, right: 100, left: 0, bottom: 0 }}>
                    <XAxis type="number" hide />
                    <YAxis type="category" dataKey="name" axisLine={false} tickLine={false} tick={tick} width={110} />
                    <ReferenceLine x={0} stroke="#a9b5af" />
                    <Tooltip cursor={{ fill: '#f3f6f4' }} formatter={(value) => cash(Number(value))} contentStyle={tooltipStyle} />
                    <Bar dataKey="value" name="Valor" radius={4} barSize={22}>
                      {comparison.map((item, index) => <Cell key={item.name} fill={index ? SECONDARY : PRIMARY} />)}
                      <LabelList dataKey="value" position="right" fill="#1d2623" fontSize={12} formatter={(value) => cash(Number(value))} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer> : <NoData text="O histórico disponível não permite separar a valorização" />}
              </Card>
            </Col>
          </Row>

          <Card className="section-card" title={<PanelTitle title="Histórico de rendimentos" subtitle="Amortização devolve principal e não soma aos rendimentos" />}>
            <Table
              size="small" rowKey="month" scroll={{ x: 640 }} pagination={{ pageSize: 6, hideOnSinglePage: true }}
              locale={{ emptyText: 'Nenhum rendimento registrado neste período' }}
              dataSource={[...data.income.history].reverse()}
              columns={[
                { title: 'Mês', dataIndex: 'month', render: (value: string) => value.split('-').reverse().join('/') },
                ...([['dividends', 'Dividendos'], ['interest', 'Juros'], ['coupons', 'Cupons'], ['other', 'Outros'], ['amortizations', 'Amortizações']] as const).map(([key, title]) => ({
                  title, dataIndex: key, align: 'right' as const, render: (value: string) => cash(value),
                })),
              ]}
            />
          </Card>
        </>
      )}

      <Card
        className="section-card" title="Meus investimentos"
      >
        <Space wrap className="investment-filters">
          <Select aria-label="Filtrar por instituição" className="table-filter" allowClear placeholder="Instituição" value={institution} onChange={(value) => setInstitution(value ?? null)} options={institutions.map((value) => ({ value, label: value }))} />
          <Select aria-label="Filtrar por tipo" className="table-filter" allowClear placeholder="Tipo" value={type} onChange={(value) => setType(value ?? null)} options={types.map((value) => ({ value, label: typeLabel(value) }))} />
        </Space>
        <Table
          rowKey="id" dataSource={rows} scroll={{ x: 1000 }} pagination={{ pageSize: 10, hideOnSinglePage: true }}
          locale={{ emptyText: 'Nenhum investimento com estes filtros' }}
          columns={[
            { title: 'Ativo', dataIndex: 'name', sorter: (a, b) => a.name.localeCompare(b.name), render: (value: string, item) => <Space wrap>{value || 'Investimento'}{item.is_stale && <Tag color="warning">Saldo de {dateLabel(item.reference_date)}</Tag>}{!item.is_reported && <Tag>Não informado pela instituição</Tag>}</Space> },
            { title: 'Código', dataIndex: 'code', render: (value: string) => value || '—' },
            { title: 'Instituição', dataIndex: 'institution_name', render: (value: string) => value || '—' },
            { title: 'Tipo', dataIndex: 'type', render: typeLabel },
            { title: 'Quantidade', dataIndex: 'quantity', align: 'right', render: (value: string | null) => (value === null ? '—' : quantityFormat.format(Number(value))) },
            { title: 'Valor investido', dataIndex: 'net_invested', align: 'right', render: (value: string | null, item) => (value === null ? '—' : money(value, item.currency_code)) },
            { title: 'Saldo atual', dataIndex: 'current_balance', align: 'right', sorter: (a, b) => Number(a.current_balance) - Number(b.current_balance), render: (value: string | null, item) => (value === null || !item.is_reported ? '—' : money(value, item.currency_code)) },
            { title: 'Lucro/prejuízo', dataIndex: 'profit', align: 'right', render: (value: string | null, item) => (value === null ? '—' : <Typography.Text type={tone(value)}>{money(value, item.currency_code)}</Typography.Text>) },
            { title: 'Rentabilidade', dataIndex: 'simple_return', align: 'right', render: (value: string | null) => (value === null ? '—' : <Typography.Text type={tone(value)}>{percent(value)}</Typography.Text>) },
          ]}
        />
      </Card>
    </main>
  )
}
