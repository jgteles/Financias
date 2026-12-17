import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8001/api/v1',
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
    if (error.response?.status === 401 && !request._retry) {
      request._retry = true
      const refresh = localStorage.getItem('refreshToken')
      if (refresh) {
        try {
          const response = await api.post('/auth/refresh/', { refresh })
          localStorage.setItem('accessToken', response.data.access)
          request.headers.Authorization = `Bearer ${response.data.access}`
          return api(request)
        } catch {
          localStorage.removeItem('accessToken')
          localStorage.removeItem('refreshToken')
          window.location.assign('/login')
        }
      }
    }
    return Promise.reject(error)
  },
)

export default api
