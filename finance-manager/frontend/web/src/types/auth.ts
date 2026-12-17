export type User = {
  id: number
  email: string
  username: string
  first_name: string
  last_name: string
  is_active: boolean
  date_joined: string
}

export type AuthResponse = {
  user: User
  access: string
  refresh: string
}
