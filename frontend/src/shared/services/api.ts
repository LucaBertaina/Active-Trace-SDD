import axios, {
  type AxiosError,
  type AxiosInstance,
  type InternalAxiosRequestConfig,
} from 'axios'
import type { ApiError, AuthTokens } from '@/shared/types/api'

const PUBLIC_PATHS = [
  '/auth/login',
  '/auth/refresh',
  '/auth/forgot-password',
  '/auth/reset-password',
  '/auth/2fa/setup',
  '/auth/2fa/verify',
]

// ── Token management (in memory + localStorage) ──

let accessToken: string | null = null
const REFRESH_TOKEN_KEY = 'trace_refresh_token'

export function getAccessToken(): string | null {
  return accessToken
}

export function setTokens(access: string, refresh: string): void {
  accessToken = access
  localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function clearTokens(): void {
  accessToken = null
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

// ── Refresh queue to prevent race conditions ──

let isRefreshing = false
let failedQueue: Array<{
  resolve: (token: string) => void
  reject: (error: unknown) => void
}> = []

function processQueue(error: unknown, token: string | null): void {
  failedQueue.forEach(({ resolve, reject }) => {
    if (error) {
      reject(error)
    } else {
      resolve(token!)
    }
  })
  failedQueue = []
}

// ── Axios instance ──

const apiClient: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── Request interceptor ──

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (accessToken && config.url) {
      const isPublic = PUBLIC_PATHS.some((path) => config.url!.startsWith(path))
      if (!isPublic) {
        config.headers.Authorization = `Bearer ${accessToken}`
      }
    }
    return config
  },
  (error) => Promise.reject(error),
)

// ── Response interceptor (transparent refresh) ──

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<{ detail?: string }>) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean
    }

    // Don't retry login, refresh, or if already retried
    if (
      !originalRequest ||
      originalRequest._retry ||
      !error.response ||
      error.response.status !== 401 ||
      (originalRequest.url && PUBLIC_PATHS.some((p) => originalRequest.url!.startsWith(p)))
    ) {
      // If refresh itself failed, force logout
      if (
        originalRequest?.url &&
        originalRequest.url.includes('/auth/refresh') &&
        error.response?.status === 401
      ) {
        clearTokens()
        window.dispatchEvent(new CustomEvent('auth:logout'))
      }
      return Promise.reject(parseApiError(error))
    }

    // Queue this request while refreshing
    if (isRefreshing) {
      return new Promise<unknown>((resolve, reject) => {
        failedQueue.push({ resolve, reject })
      })
        .then((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return apiClient(originalRequest)
        })
        .catch((err) => Promise.reject(err))
    }

    originalRequest._retry = true
    isRefreshing = true

    try {
      const refreshToken = getStoredRefreshToken()
      if (!refreshToken) {
        throw new Error('No refresh token')
      }

      const response = await axios.post<AuthTokens>(
        `${
          import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
        }/auth/refresh`,
        { refresh_token: refreshToken },
      )

      const { access_token, refresh_token } = response.data
      setTokens(access_token, refresh_token)

      processQueue(null, access_token)
      originalRequest.headers.Authorization = `Bearer ${access_token}`
      return apiClient(originalRequest)
    } catch (refreshError) {
      processQueue(refreshError, null)
      clearTokens()
      window.dispatchEvent(new CustomEvent('auth:logout'))
      return Promise.reject(parseApiError(refreshError as AxiosError<{ detail?: string }>))
    } finally {
      isRefreshing = false
    }
  },
)

// ── Error parser ──

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function parseApiError(error: AxiosError<any>): ApiError {
  if (error.response) {
    return {
      status: error.response.status,
      message:
        error.response.data?.detail || error.response.statusText || 'Error del servidor',
      detail: error.response.data?.detail,
    }
  }
  if (error.request) {
    return {
      status: 0,
      message: 'Error de conexión. Verifique su conexión a internet.',
    }
  }
  return {
    status: 0,
    message: error.message || 'Error desconocido',
  }
}

// ── Typed HTTP helpers ──

export async function get<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  const response = await apiClient.get<T>(url, { params })
  return response.data
}

export async function post<T>(url: string, body?: unknown): Promise<T> {
  const response = await apiClient.post<T>(url, body)
  return response.data
}

export async function patch<T>(url: string, body?: unknown): Promise<T> {
  const response = await apiClient.patch<T>(url, body)
  return response.data
}

export async function del<T>(url: string): Promise<T> {
  const response = await apiClient.delete<T>(url)
  return response.data
}

export default apiClient
