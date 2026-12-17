import axios from 'axios'
import { ENV } from '@/config/env'

const SESSION_KEY = 'retainiq_session'

export function readStoredSession() {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function writeStoredSession(session) {
  try {
    if (!session) {
      window.localStorage.removeItem(SESSION_KEY)
    } else {
      window.localStorage.setItem(SESSION_KEY, JSON.stringify(session))
    }
  } catch {
    // Ignore storage quota errors
  }
}

export const apiClient = axios.create({
  baseURL: ENV.API_URL,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export function setAuthToken(token) {
  if (token) {
    apiClient.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    delete apiClient.defaults.headers.common.Authorization
  }
}

let inFlightRefresh = null
let onUnauthorizedCallback = null

export function registerUnauthorizedHandler(handler) {
  onUnauthorizedCallback = handler
}

export async function refreshAccessToken() {
  const stored = readStoredSession()
  const refreshToken = stored?.tokens?.refresh_token
  if (!refreshToken) {
    writeStoredSession(null)
    setAuthToken(null)
    if (onUnauthorizedCallback) onUnauthorizedCallback()
    return null
  }

  if (!inFlightRefresh) {
    inFlightRefresh = axios
      .post(`${ENV.API_URL}/auth/refresh`, { refresh_token: refreshToken }, { timeout: 60000 })
      .then((res) => {
        writeStoredSession(res.data)
        setAuthToken(res.data?.tokens?.access_token)
        return res.data
      })
      .catch((err) => {
        writeStoredSession(null)
        setAuthToken(null)
        if (onUnauthorizedCallback) onUnauthorizedCallback()
        throw err
      })
      .finally(() => {
        inFlightRefresh = null
      })
  }

  return inFlightRefresh
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const status = error.response?.status

    if (
      status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      originalRequest.url?.includes('/auth/login') ||
      originalRequest.url?.includes('/auth/register') ||
      originalRequest.url?.includes('/auth/refresh')
    ) {
      return Promise.reject(error)
    }

    originalRequest._retry = true
    const nextSession = await refreshAccessToken()
    if (!nextSession?.tokens?.access_token) {
      return Promise.reject(error)
    }
    originalRequest.headers.Authorization = `Bearer ${nextSession.tokens.access_token}`
    return apiClient(originalRequest)
  },
)

export function extractApiError(err, fallback = 'Request failed. Please try again.') {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
  return err?.message || fallback
}
