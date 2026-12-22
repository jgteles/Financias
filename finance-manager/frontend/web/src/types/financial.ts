import type { BankingConnection } from './banking'

export type BankAccount = {
  id: number
  pluggy_id: string
  connection: number
  type: 'BANK' | 'CREDIT'
  subtype: string
  number: string
  name: string
  marketing_name: string
  balance: string
  currency_code: string
  owner: string
  tax_number: string
}

export type BankTransaction = {
  id: number
  pluggy_id: string
  account: number
  description: string
  description_raw: string
  amount: string
  amount_in_account_currency: string | null
  balance: string | null
  currency_code: string
  date: string
  category: string
  category_id: string
  custom_category: string
  /** As duas contas estão cadastradas no site: não conta como gasto nem como entrada. */
  is_internal_transfer: boolean
  status: 'PENDING' | 'POSTED'
  type: 'DEBIT' | 'CREDIT'
}

export type DashboardData = {
  accounts: BankAccount[]
  transactions: BankTransaction[]
  connections: BankingConnection[]
}
