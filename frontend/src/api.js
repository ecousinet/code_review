import axios from 'axios'

import { useAuthStore } from './stores/auth'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
})

let refreshPromise = null

api.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const auth = useAuthStore()
    const original = error.config
    const isAuthRequest = original?.url?.startsWith('/auth/')
    if (error.response?.status !== 401 || original?._retry || !auth.refreshToken || isAuthRequest) {
      return Promise.reject(error)
    }

    original._retry = true
    refreshPromise ||= axios
      .post(`${api.defaults.baseURL}/auth/refresh`, { refresh: auth.refreshToken })
      .then(({ data }) => {
        auth.accessToken = data.access
        return data.access
      })
      .catch((refreshError) => {
        auth.logout()
        window.location.assign('/login')
        throw refreshError
      })
      .finally(() => {
        refreshPromise = null
      })

    const access = await refreshPromise
    original.headers.Authorization = `Bearer ${access}`
    return api(original)
  },
)

export async function connectBankProvider({ provider, credentials, providerBaseUrl = '' }) {
  const body = { provider, credentials }
  if (providerBaseUrl) body.provider_base_url = providerBaseUrl
  const { data } = await api.post('/banking/connect', body)
  return data
}

export default api
