export interface User {
  id: string
  email: string
  nombre: string
  apellido: string
  rol: string
  avatar_url?: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  user: User
}

export interface TwoFactorVerifyRequest {
  code: string
}

export interface TwoFactorVerifyResponse {
  verified: boolean
}

export interface TwoFactorSetupResponse {
  secret: string
  qr_code: string
}

export interface SessionResponse {
  user: User
  permissions: string[]
}

export interface ForgotPasswordRequest {
  email: string
}

export interface ForgotPasswordResponse {
  message: string
}

export interface ResetPasswordRequest {
  token: string
  password: string
}

export interface ResetPasswordResponse {
  message: string
}

export interface RefreshResponse {
  access_token: string
  refresh_token: string
}

export interface AuthState {
  user: User | null
  permissions: string[]
  isLoading: boolean
  isAuthenticated: boolean
}

export type AuthAction =
  | { type: 'LOGIN_START' }
  | { type: 'LOGIN_SUCCESS'; payload: { user: User; permissions: string[] } }
  | { type: 'LOGIN_FAILURE' }
  | { type: 'LOGOUT' }
  | { type: 'SESSION_LOADING' }
  | { type: 'SESSION_LOADED'; payload: { user: User; permissions: string[] } }
  | { type: 'SESSION_ERROR' }

export interface AuthContextType extends AuthState {
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  hasPermission: (permission: string) => boolean
  hasAnyPermission: (permissions: string[]) => boolean
}
