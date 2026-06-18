import { useMemo } from 'react'
import {
  LayoutDashboard,
  GraduationCap,
  ClipboardList,
  CalendarCheck,
  DollarSign,
  ClipboardCheck,
  Settings,
  type LucideIcon,
} from 'lucide-react'
import type { NavItem } from '@/features/layout/types/navigation'
import { usePermissions } from '@/shared/hooks/usePermissions'

const ALL_NAV_ITEMS: NavItem[] = [
  {
    label: 'Dashboard',
    icon: LayoutDashboard as LucideIcon,
    path: '/dashboard',
  },
  {
    label: 'Académico',
    icon: GraduationCap as LucideIcon,
    path: '/academico',
    requiredPermission: 'academico:leer',
  },
  {
    label: 'Coordinación',
    icon: ClipboardList as LucideIcon,
    path: '/coordinacion',
    requiredPermission: 'equipos:leer',
  },
  {
    label: 'Encuentros',
    icon: CalendarCheck as LucideIcon,
    path: '/encuentros',
    requiredPermission: 'encuentros:leer',
  },
  {
    label: 'Liquidaciones',
    icon: DollarSign as LucideIcon,
    path: '/finanzas/liquidaciones',
    requiredPermission: 'liquidaciones:ver',
  },
  {
    label: 'Auditoría',
    icon: ClipboardCheck as LucideIcon,
    path: '/admin/auditoria',
    requiredPermission: 'auditoria:ver',
  },
  {
    label: 'Admin',
    icon: Settings as LucideIcon,
    path: '/admin',
    requiredPermission: 'estructura:gestionar',
  },
]

export function useNavigation() {
  const { hasPermission } = usePermissions()

  const filteredItems = useMemo(() => {
    return ALL_NAV_ITEMS.filter((item) => {
      if (!item.requiredPermission) return true
      return hasPermission(item.requiredPermission)
    })
  }, [hasPermission])

  return { navItems: filteredItems }
}
