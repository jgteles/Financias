import axios from 'axios'

let loginRedirectStarted = false

function redirectToLogin() {
  localStorage.removeItem('accessToken')
  localStorage.removeItem('refreshToken')
  if (loginRedirectStarted || window.location.pathname === '/login') return
  loginRedirectStarted = true
  window.location.assign('/login')
}

// O servidor troca o token de renovação a cada uso e invalida o anterior: é preciso guardar
// o novo e fazer uma única renovação por vez, senão a sessão cai.
let refreshing: Promise<string> | null = null

function refreshSession(refresh: string) {
  refreshing ??= api.post<{ access: string; refresh?: string }>('/auth/refresh/', { refresh })
    .then(({ data }) => {
      localStorage.setItem('accessToken', data.access)
      if (data.refresh) localStorage.setItem('refreshToken', data.refresh)
      return data.access
    })
    .finally(() => { refreshing = null })
  return refreshing
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const access = localStorage.getItem('accessToken')
  if (access) config.headers.Authorization = `Bearer ${access}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const request = error.config
    if (error.response?.status === 401 && request?.url?.includes('/auth/refresh')) {
      redirectToLogin()
      return Promise.reject(error)
    }

    if (error.response?.status === 401 && !request._retry) {
      request._retry = true
      const refresh = localStorage.getItem('refreshToken')
      if (refresh) {
        try {
          request.headers.Authorization = `Bearer ${await refreshSession(refresh)}`
          return api(request)
        } catch {
          redirectToLogin()
        }
      }
    }
    return Promise.reject(error)
  },
)

export default api
