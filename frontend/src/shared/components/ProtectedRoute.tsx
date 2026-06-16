import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '@/shared/contexts/AuthContext'
import { Spinner } from '@/shared/components/Spinner'

export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  if (!isAuthenticated) {
    const redirectParam = location.pathname + location.search
    return <Navigate to={`/login?redirect=${encodeURIComponent(redirectParam)}`} replace />
  }

  return <Outlet />
}
