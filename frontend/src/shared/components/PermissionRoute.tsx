import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '@/shared/contexts/AuthContext'
import { Spinner } from '@/shared/components/Spinner'
import ForbiddenPage from '@/features/auth/pages/ForbiddenPage'

interface PermissionRouteProps {
  permission: string
}

export function PermissionRoute({ permission }: PermissionRouteProps) {
  const { isAuthenticated, isLoading, hasPermission } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  if (!isAuthenticated) {
    const redirectParam = location.pathname + location.search
    return <Navigate to={`/login?redirect=${encodeURIComponent(redirectParam)}`} replace />
  }

  if (!hasPermission(permission)) {
    return <ForbiddenPage />
  }

  return <Outlet />
}
