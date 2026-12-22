import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Card, DatePicker, Empty, Segmented, Spin, Typography, message } from 'antd'
import dayjs, { type Dayjs } from 'dayjs'
import { useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import CategoryPicker from '../components/CategoryPicker'
import api from '../services/api'
import { chart, palette } from '../theme'
import type { BankTransaction } from '../types/financial'
import { knownCategories, transactionCategory } from '../utils/categories'

type Period = 'mensal' | 'trimestral' | 'anual' | 'personalizado'
type Flow = 'gastos' | 'entradas'
type Range = [Dayjs, Dayjs]

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const compact = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
const fullDate = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })
const shortDate = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: '2-digit' })
const monthName = new Intl.DateTimeFormat('pt-BR', { month: 'short' })
const monthTitle = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' })

const periods: { value: Period; label: string }[] = [
  { value: 'mensal', label: 'Este mês' },
  { value: 'trimestral', label: '3 meses' },
  { value: 'anual', label: '12 meses' },
  { value: 'personalizado', label: 'Personalizado' },
]
const flows: Record<Flow, { label: string; color: string; list: string; items: string }> = {
  gastos: { label: 'Gastos', color: palette.orange, list: 'Maiores despesas', items: 'despesas' },
  entradas: { label: 'Entradas', color: palette.lime, list: 'Maiores entradas', items: 'entradas' },
}
const INTERNAL = 'Entre contas cadastradas aqui'
const CATEGORY_ROWS = 8
const ITEM_ROWS = 10

const valueOf = (transaction: BankTransaction) => Math.abs(Number(transaction.amount || 0))
const sum = (items: BankTransaction[]) => items.reduce((total, item) => total + valueOf(item), 0)
const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`

function periodRange(period: Period, custom: Range): Range {
  const today = dayjs()
  if (period === 'mensal') return [today.startOf('month'), today]
  if (period === 'trimestral') return [today.subtract(2, 'month').startOf('month'), today]
  if (period === 'anual') return [today.subtract(11, 'month').startOf('month'), today]
  return custom
}

/** Barras por dia, semana ou mês, para o gráfico ter leitura útil em qualquer período. */
function buildBars([start, end]: Range, transactions: BankTransaction[]) {
  const days = end.startOf('day').diff(start.startOf('day'), 'day') + 1
  const unit = days <= 45 ? 'day' : days <= 120 ? 'week' : 'month'
  const bars: { label: string; title: string; from: number; gastos: number; entradas: number }[] = []
  let cursor = start.startOf('day')
  while (!cursor.isAfter(end, 'day')) {
    const next = unit === 'month' ? cursor.startOf('month').add(1, 'month') : cursor.add(unit === 'week' ? 7 : 1, 'day')
    const last = next.subtract(1, 'day').isAfter(end) ? end : next.subtract(1, 'day')
    const date = cursor.toDate()
    bars.push({
      label: unit === 'month' ? `${monthName.format(date).replace('.', '')}/${cursor.format('YY')}` : cursor.format('DD/MM'),
      title: unit === 'month' ? monthTitle.format(date) : unit === 'day' ? fullDate.format(date) : `${cursor.format('DD/MM')} a ${last.format('DD/MM')}`,
      from: cursor.valueOf(), gastos: 0, entradas: 0,
    })
    cursor = next
  }
  transactions.forEach((item) => {
    const time = new Date(item.date).getTime()
    const bar = bars.filter((candidate) => candidate.from <= time).pop()
    if (bar) bar[item.type === 'DEBIT' ? 'gastos' : 'entradas'] += valueOf(item)
  })
  return { bars, days, unit: { day: 'por dia', week: 'por semana', month: 'por mês' }[unit] }
}

export default function SpendingPage() {
  const [period, setPeriod] = useState<Period>('mensal')
  const [custom, setCustom] = useState<Range>(() => [dayjs().startOf('month'), dayjs()])
  const [flow, setFlow] = useState<Flow>('gastos')
  const [category, setCategory] = useState<string | null>(null)
  const [allCategories, setAllCategories] = useState(false)
  const [allItems, setAllItems] = useState(false)

  const [notice, noticeHolder] = message.useMessage()
  const queryClient = useQueryClient()

  const range = useMemo(() => periodRange(period, custom), [period, custom])
  const [start, end] = [range[0].startOf('day').toISOString(), range[1].endOf('day').toISOString()]
  const query = useQuery({
    queryKey: ['transactions', start, end],
    queryFn: () => api.get<BankTransaction[]>('/transactions/', { params: { start, end } }).then((response) => response.data),
  })
  const classify = useMutation({
    mutationFn: ({ id, name }: { id: number; name: string }) => api.patch<BankTransaction>(`/transactions/${id}/`, { custom_category: name }).then((response) => response.data),
    onSuccess: (saved) => {
      // Vale para todos os períodos já carregados, sem buscar tudo de novo.
      queryClient.setQueriesData<BankTransaction[]>({ queryKey: ['transactions'] }, (items) => items?.map((item) => (item.id === saved.id ? saved : item)))
      // Mudar um lado de uma transferência também muda se o outro lado conta.
      void queryClient.invalidateQueries({ queryKey: ['transactions'] })
      void notice.success(`Categoria salva: ${transactionCategory(saved)}`)
    },
    onError: () => void notice.error('Não foi possível salvar a categoria. Tente de novo.'),
  })

  const view = useMemo(() => {
    const all = [...(query.data ?? [])].sort((a, b) => valueOf(b) - valueOf(a))
    // Entre duas contas cadastradas o dinheiro só mudou de lugar: fica visível à parte, fora das somas.
    const counted = all.filter((item) => !item.is_internal_transfer)
    const expenses = counted.filter((item) => item.type === 'DEBIT')
    const income = counted.filter((item) => item.type === 'CREDIT')
    const transfers = all.filter((item) => item.is_internal_transfer && item.type === (flow === 'gastos' ? 'DEBIT' : 'CREDIT'))
    const items = flow === 'gastos' ? expenses : income
    const totals = { gastos: sum(expenses), entradas: sum(income) }

    const groups = new Map<string, { amount: number; count: number }>()
    items.forEach((item) => {
      const name = transactionCategory(item)
      const group = groups.get(name) ?? { amount: 0, count: 0 }
      groups.set(name, { amount: group.amount + valueOf(item), count: group.count + 1 })
    })
    const categories = [...groups].map(([name, group]) => ({ name, ...group })).sort((a, b) => b.amount - a.amount)
    const options = [...new Set([...knownCategories, ...all.map(transactionCategory)])].sort((a, b) => a.localeCompare(b, 'pt-BR'))

    return { items, transfers, transfersTotal: sum(transfers), options, counts: { gastos: expenses.length, entradas: income.length }, totals, categories, ...buildBars(range, counted) }
  }, [query.data, range, flow])

  const showTransfers = category === INTERNAL && view.transfers.length > 0
  const selected = showTransfers || view.categories.some((item) => item.name === category) ? category : null
  const listed = showTransfers ? view.transfers : selected ? view.items.filter((item) => transactionCategory(item) === selected) : view.items
  const visibleItems = allItems ? listed : listed.slice(0, ITEM_ROWS)
  const visibleCategories = allCategories ? view.categories : view.categories.slice(0, CATEGORY_ROWS)
  const largest = view.categories[0]?.amount || 1
  const balance = view.totals.entradas - view.totals.gastos

  const changePeriod = (next: Period) => {
    if (next === 'personalizado') setCustom(range)
    setPeriod(next)
    setAllItems(false)
  }
  const chooseCategory = (name: string | null) => {
    setCategory(name === selected ? null : name)
    setAllItems(false)
  }
  const chooseFlow = (next: Flow) => {
    setFlow(next)
    setCategory(null)
    setAllItems(false)
  }

  const heading = (
    <div className="page-heading page-heading-row spending-heading">
      <div>
        <Typography.Title level={2}>Gastos</Typography.Title>
        <Typography.Text type="secondary">{fullDate.format(range[0].toDate())} a {fullDate.format(range[1].toDate())}</Typography.Text>
      </div>
      <div className="spending-period">
        <Segmented aria-label="Período" value={period} options={periods} onChange={(value) => changePeriod(value as Period)} />
        {period === 'personalizado' && (
          <DatePicker.RangePicker
            aria-label="Datas do período" format="DD/MM/YYYY" allowClear={false} value={custom}
            disabledDate={(date) => date.isAfter(dayjs(), 'day')}
            onChange={(dates) => { if (dates?.[0] && dates[1]) setCustom([dates[0], dates[1]]) }}
          />
        )}
      </div>
    </div>
  )

  if (query.isPending) {
    return <main className="page-container">{heading}<div className="page-loading"><Spin size="large" description="Carregando gastos…"><div /></Spin></div></main>
  }
  if (query.isError) {
    return (
      <main className="page-container">
        {heading}
        <Alert type="error" showIcon title="Não foi possível carregar suas movimentações." action={<Button onClick={() => void query.refetch()}>Tentar de novo</Button>} />
      </main>
    )
  }

  return (
    <main className="page-container">
      {heading}
      {noticeHolder}
      <section className="spending-flow" aria-label="Gastos e entradas">
        <div className="spending-flow-head">
          {(Object.keys(flows) as Flow[]).map((key) => (
            <button key={key} type="button" className={`spending-flow-tab is-${key}`} aria-pressed={flow === key} onClick={() => chooseFlow(key)}>
              <span>{flows[key].label}</span>
              <strong>{currency.format(view.totals[key])}</strong>
              <span>{plural(view.counts[key], 'movimentação', 'movimentações')}</span>
            </button>
          ))}
          <dl className="spending-flow-facts">
            <div><dt>{balance < 0 ? 'Gastou a mais do que entrou' : 'Sobrou no período'}</dt><dd>{currency.format(Math.abs(balance))}</dd></div>
            <div><dt>Média de gastos por dia</dt><dd>{currency.format(view.totals.gastos / view.days)}</dd></div>
          </dl>
        </div>
        <div className="spending-chart">
          <h3>{flows[flow].label} {view.unit}</h3>
          {view.totals[flow] ? (
            <div className="spending-chart-plot" role="img" aria-label={`${flows[flow].label} ${view.unit}. Total de ${currency.format(view.totals[flow])}.`}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={view.bars} margin={{ top: 8, right: 0, left: 0, bottom: 0 }} accessibilityLayer={false}>
                  <CartesianGrid vertical={false} stroke={chart.grid} />
                  <XAxis dataKey="label" axisLine={false} tickLine={false} tick={chart.tick} minTickGap={24} dy={6} />
                  <YAxis axisLine={false} tickLine={false} tick={chart.tick} tickFormatter={(value: number) => compact.format(value)} width={56} />
                  <Tooltip
                    cursor={{ fill: chart.cursor }} formatter={(value) => currency.format(Number(value))}
                    labelFormatter={(label, items) => items?.[0]?.payload?.title ?? label}
                    contentStyle={chart.tooltip} itemStyle={{ color: palette.ink }}
                  />
                  <Bar dataKey={flow} name={flows[flow].label} fill={flows[flow].color} radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={`Nenhum registro de ${flows[flow].label.toLowerCase()} neste período`} />}
        </div>
      </section>

      {view.items.length + view.transfers.length > 0 && (
        <div className="spending-detail">
          <section aria-labelledby="spending-categories">
            <div className="spending-section-head"><Typography.Title level={3} id="spending-categories">Por categoria</Typography.Title></div>
            <ul className="spending-categories">
              {visibleCategories.map((item) => (
                <li key={item.name}>
                  <button type="button" aria-pressed={selected === item.name} onClick={() => chooseCategory(item.name)}>
                    <span className="spending-name">{item.name}</span>
                    <strong>{currency.format(item.amount)}</strong>
                    <span className="flow-bar" aria-hidden="true"><span className={`is-${flow}`} style={{ width: `${(item.amount / largest) * 100}%` }} /></span>
                    <span className="spending-share">{Math.round((item.amount / view.totals[flow]) * 100)}%</span>
                  </button>
                </li>
              ))}
            </ul>
            {view.categories.length > CATEGORY_ROWS && (
              <Button type="link" onClick={() => setAllCategories((value) => !value)}>{allCategories ? 'Mostrar menos' : `Mostrar todas as ${view.categories.length} categorias`}</Button>
            )}
            {view.transfers.length > 0 && (
              <div className="spending-excluded">
                <Typography.Text type="secondary">Fora dos totais</Typography.Text>
                <div className="spending-categories">
                  <button type="button" aria-pressed={showTransfers} onClick={() => chooseCategory(INTERNAL)}>
                    <span className="spending-name">{INTERNAL}</span>
                    <strong>{currency.format(view.transfersTotal)}</strong>
                  </button>
                </div>
              </div>
            )}
          </section>

          <section aria-labelledby="spending-expenses">
            <div className="spending-section-head">
              <Typography.Title level={3} id="spending-expenses" aria-live="polite">{selected ?? flows[flow].list}</Typography.Title>
              {selected && <Button size="small" onClick={() => chooseCategory(null)}>Ver todas as categorias</Button>}
            </div>
            <Card styles={{ body: { padding: 0 } }}>
              {!listed.length && <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Só há transferências entre contas cadastradas neste período" />}
              <ul className="spending-expenses">
                {visibleItems.map((item) => (
                  <li key={item.id}>
                    <time dateTime={item.date}>{shortDate.format(new Date(item.date))}</time>
                    <span className="spending-expense-text">
                      <span title={item.description}>{item.description || 'Sem descrição'}</span>
                      <CategoryPicker
                        transaction={item} categories={view.options}
                        saving={classify.isPending && classify.variables.id === item.id}
                        onChange={(name) => classify.mutate({ id: item.id, name })}
                      />
                    </span>
                    <strong>{currency.format(valueOf(item))}</strong>
                  </li>
                ))}
              </ul>
            </Card>
            {listed.length > ITEM_ROWS && (
              <Button type="link" onClick={() => setAllItems((value) => !value)}>{allItems ? 'Mostrar menos' : `Mostrar todas as ${listed.length} ${flows[flow].items}`}</Button>
            )}
          </section>
        </div>
      )}
    </main>
  )
}
