import { post, get } from '@/shared/services/api'
import type {
  LoginRequest,
  LoginResponse,
  SessionResponse,
  ForgotPasswordRequest,
  ForgotPasswordResponse,
  ResetPasswordRequest,
  ResetPasswordResponse,
  TwoFactorVerifyRequest,
  TwoFactorVerifyResponse,
  TwoFactorSetupResponse,
  RefreshResponse,
} from '@/shared/types/auth'

export const authApi = {
  login(email: string, password: string): Promise<LoginResponse> {
    return post<LoginResponse>('/auth/login', { email, password } as LoginRequest)
  },

  refreshToken(refreshToken: string): Promise<RefreshResponse> {
    return post<RefreshResponse>('/auth/refresh', { refresh_token: refreshToken })
  },

  logout(): Promise<void> {
    return post<void>('/auth/logout')
  },

  forgotPassword(email: string): Promise<ForgotPasswordResponse> {
    return post<ForgotPasswordResponse>('/auth/forgot-password', {
      email,
    } as ForgotPasswordRequest)
  },

  resetPassword(token: string, password: string): Promise<ResetPasswordResponse> {
    return post<ResetPasswordResponse>('/auth/reset-password', {
      token,
      password,
    } as ResetPasswordRequest)
  },

  verify2fa(code: string): Promise<TwoFactorVerifyResponse> {
    return post<TwoFactorVerifyResponse>('/auth/2fa/verify', { code } as TwoFactorVerifyRequest)
  },

  setup2fa(): Promise<TwoFactorSetupResponse> {
    return post<TwoFactorSetupResponse>('/auth/2fa/setup')
  },

  getSession(): Promise<SessionResponse> {
    return get<SessionResponse>('/auth/session')
  },
}
