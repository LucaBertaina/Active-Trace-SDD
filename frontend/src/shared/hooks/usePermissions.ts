import { useAuth } from '@/shared/contexts/AuthContext'

export function usePermissions() {
  const { hasPermission, hasAnyPermission } = useAuth()

  return { hasPermission, hasAnyPermission }
}
