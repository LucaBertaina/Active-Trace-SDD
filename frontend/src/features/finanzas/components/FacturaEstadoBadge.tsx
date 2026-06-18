import { StatusBadge } from '@/shared/components/ui/StatusBadge'

interface FacturaEstadoBadgeProps {
  estado: 'PENDIENTE' | 'ABONADA'
}

export function FacturaEstadoBadge({ estado }: FacturaEstadoBadgeProps) {
  const variant = estado === 'ABONADA' ? 'success' : 'warning'
  return <StatusBadge variant={variant}>{estado}</StatusBadge>
}
