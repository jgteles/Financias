export type BankingConnection = {
  id: number
  provider: string
  item_id: string
  status: 'pending' | 'connected' | 'updating' | 'login_error' | 'outdated' | 'disconnected'
  institution_name: string
  consent_expires_at: string | null
  last_sync_at: string | null
  created_at: string
  updated_at: string
}
