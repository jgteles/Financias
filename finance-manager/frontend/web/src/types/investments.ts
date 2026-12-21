export type Period = 'month' | 'year' | '12m' | 'total'

export type AssetClass = 'variable_income' | 'fixed_income' | 'funds' | 'retirement' | 'coe' | 'other'

export type Investment = {
  id: number
  connection: number
  institution_name: string
  name: string
  code: string
  type: string
  subtype: string
  quantity: string | null
  current_balance: string | null
  currency_code: string
  reference_date: string | null
  is_reported: boolean
  last_synced_at: string | null
  net_invested: string | null
  profit: string | null
  simple_return: string | null
  is_stale: boolean
}

type IncomeKinds = {
  dividends: string
  interest: string
  coupons: string
  other: string
  amortizations: string
}

export type Income = IncomeKinds & {
  received_in_cash: string
  reinvested: string
  total: string
  pending: string
  history: (IncomeKinds & { month: string })[]
}

export type DataQuality = {
  available: boolean
  status: 'ok' | 'partial' | 'stale' | 'unavailable'
  is_stale: boolean
  reason: string | null
  message: string | null
  warnings: { code: string; message: string }[]
}

export type Method = {
  value: string | null
  available: boolean
  reason: string | null
  message: string | null
  start_date: string | null
  end_date: string | null
}

export type Profitability = {
  period: Period
  currency_code: string
  reference_date: string | null
  current_balance: string | null
  net_invested: string | null
  net_invested_source: 'transactions' | 'snapshot' | 'provider' | null
  realized_profit: string | null
  unrealized_profit: string | null
  valuation_gain: string | null
  total_profit: string | null
  income: Income
  methods: {
    simple: Method & { value_with_income: string | null }
    twr: Method & { series: { date: string; value: string }[] }
    xirr: Method
  }
  data_quality: DataQuality
}

export type PortfolioSnapshot = {
  snapshot_date: string
  reference_date: string | null
  is_stale: boolean | null
  total_balance: string
  invested_amount: string | null
  simple_return: string | null
}

export type InvestmentSummary = {
  allocation: { type: string; balance: string; percentage: string }[]
  last_synced_at: string | null
  sync: {
    connection: number
    institution_name: string
    status: 'pending' | 'syncing' | 'success' | 'partial' | 'error'
    last_success_at: string | null
    error_message: string
  }[]
}

export type B3ImportResult = {
  confirmed: boolean
  kind: 'trades' | 'movements'
  imported: number
  start_date: string | null
  end_date: string | null
  institutions: string[]
  assets: {
    code: string
    name: string
    imported: number
    covered: number
    repeated: number
    kept_original: boolean
    position: string | null
    explained_quantity: string
    was_complete: boolean
    complete: boolean
    net_invested: string | null
  }[]
  divergences: { code: string; date: string; type: 'buy' | 'sell'; b3_quantity: string; pluggy_quantity: string }[]
  unmatched: string[]
  ignored: { label: string; count: number }[]
}
