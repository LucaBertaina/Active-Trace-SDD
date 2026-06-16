import {
  createContext,
  useContext,
  useReducer,
  useEffect,
  useCallback,
  type ReactNode,
} from 'react'
import { useNavigate } from 'react-router-dom'
import type { AuthState, AuthAction, AuthContextType } from '@/shared/types/auth'
import {
  getStoredRefreshToken,
  setTokens,
  clearTokens,
} from '@/shared/services/api'
import { authApi } from '@/features/auth/services/auth.api'

function authReducer(state: AuthState, action: AuthAction): AuthState {
  switch (action.type) {
    case 'LOGIN_START':
      return { ...state, isLoading: true }
    case 'LOGIN_SUCCESS':
      return {
        user: action.payload.user,
        permissions: action.payload.permissions,
        isLoading: false,
        isAuthenticated: true,
      }
    case 'LOGIN_FAILURE':
      return { ...state, isLoading: false }
    case 'LOGOUT':
      return { user: null, permissions: [], isLoading: false, isAuthenticated: false }
    case 'SESSION_LOADING':
      return { ...state, isLoading: true }
    case 'SESSION_LOADED':
      return {
        user: action.payload.user,
        permissions: action.payload.permissions,
        isLoading: false,
        isAuthenticated: true,
      }
    case 'SESSION_ERROR':
      return { user: null, permissions: [], isLoading: false, isAuthenticated: false }
    default:
      return state
  }
}

const initialState: AuthState = {
  user: null,
  permissions: [],
  isLoading: true,
  isAuthenticated: false,
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(authReducer, initialState)
  const navigate = useNavigate()

  const loadSession = useCallback(async () => {
    dispatch({ type: 'SESSION_LOADING' })
    try {
      const sessionData = await authApi.getSession()
      dispatch({
        type: 'SESSION_LOADED',
        payload: {
          user: sessionData.user,
          permissions: sessionData.permissions,
        },
      })
    } catch {
      clearTokens()
      dispatch({ type: 'SESSION_ERROR' })
    }
  }, [])

  // Hydrate session on mount if refresh token exists
  useEffect(() => {
    const refreshToken = getStoredRefreshToken()
    if (refreshToken) {
      loadSession()
    } else {
      dispatch({ type: 'SESSION_ERROR' })
    }
  }, [loadSession])

  // Listen for forced logout from API interceptor
  useEffect(() => {
    const handleForcedLogout = () => {
      clearTokens()
      dispatch({ type: 'LOGOUT' })
      navigate('/login', { replace: true })
    }
    window.addEventListener('auth:logout', handleForcedLogout)
    return () => window.removeEventListener('auth:logout', handleForcedLogout)
  }, [navigate])

  const login = useCallback(
    async (email: string, password: string) => {
      dispatch({ type: 'LOGIN_START' })
      try {
        const loginResponse = await authApi.login(email, password)
        setTokens(loginResponse.access_token, loginResponse.refresh_token)

        // Load full session
        const sessionData = await authApi.getSession()
        dispatch({
          type: 'LOGIN_SUCCESS',
          payload: {
            user: sessionData.user,
            permissions: sessionData.permissions,
          },
        })
      } catch (error) {
        dispatch({ type: 'LOGIN_FAILURE' })
        throw error
      }
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      await authApi.logout()
    } catch {
      // Even if API fails, clear local state
    } finally {
      clearTokens()
      dispatch({ type: 'LOGOUT' })
      navigate('/login', { replace: true })
    }
  }, [navigate])

  const hasPermission = useCallback(
    (permission: string): boolean => {
      return state.permissions.includes(permission)
    },
    [state.permissions],
  )

  const hasAnyPermission = useCallback(
    (permissions: string[]): boolean => {
      return permissions.some((p) => state.permissions.includes(p))
    },
    [state.permissions],
  )

  return (
    <AuthContext.Provider
      value={{
        ...state,
        login,
        logout,
        hasPermission,
        hasAnyPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
