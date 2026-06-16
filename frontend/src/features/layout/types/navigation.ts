import type { LucideIcon } from 'lucide-react'

export interface NavItem {
  label: string
  icon: LucideIcon
  path: string
  requiredPermission?: string
  children?: NavItem[]
}
