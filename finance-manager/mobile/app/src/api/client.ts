export const API_URL = 'http://localhost:8001/api/v1'

export async function apiGet(path: string, accessToken?: string) {
  return fetch(`${API_URL}${path}`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : undefined,
  })
}
