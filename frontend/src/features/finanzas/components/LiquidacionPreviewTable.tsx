import { Badge } from '@/shared/components/ui/badge'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Button } from '@/shared/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import { Lock } from 'lucide-react'
import type { LiquidacionPreviewItem } from '@/features/finanzas/types'

interface LiquidacionPreviewTableProps {
  items: LiquidacionPreviewItem[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
  onCerrarLiquidacion?: (id: string) => void
  onRowClick?: (item: LiquidacionPreviewItem) => void
}

export function LiquidacionPreviewTable({
  items,
  isLoading,
  error,
  onRetry,
  onCerrarLiquidacion,
  onRowClick,
}: LiquidacionPreviewTableProps) {
  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  if (error) {
    return (
      <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
        <p className="text-sm text-destructive">{error}</p>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry}>
            Reintentar
          </Button>
        )}
      </div>
    )
  }

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-center">
        <p className="text-sm text-muted-foreground">No hay liquidaciones para este período</p>
      </div>
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Usuario</TableHead>
            <TableHead>Rol</TableHead>
            <TableHead className="text-right">Monto Base</TableHead>
            <TableHead className="text-right">Monto Plus</TableHead>
            <TableHead className="text-right">Total</TableHead>
            <TableHead>NEXO</TableHead>
            <TableHead>Estado</TableHead>
            <TableHead className="text-right">Acciones</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {items.map((item) => (
            <TableRow
              key={item.id}
              className="cursor-pointer"
              onClick={() => onRowClick?.(item)}
            >
              <TableCell className="font-medium">
                {item.usuario_apellido}, {item.usuario_nombre}
              </TableCell>
              <TableCell>{item.rol}</TableCell>
              <TableCell className="text-right">
                ${item.monto_base.toLocaleString('es-AR')}
              </TableCell>
              <TableCell className="text-right">
                ${item.monto_plus.toLocaleString('es-AR')}
              </TableCell>
              <TableCell className="text-right font-medium">
                ${item.total.toLocaleString('es-AR')}
              </TableCell>
              <TableCell>
                {item.es_nexo ? (
                  <Badge variant="info">NEXO</Badge>
                ) : (
                  <span className="text-muted-foreground">—</span>
                )}
              </TableCell>
              <TableCell>
                <StatusBadge
                  variant={item.estado === 'CERRADA' ? 'success' : 'pending'}
                >
                  {item.estado}
                </StatusBadge>
              </TableCell>
              <TableCell className="text-right">
                {item.estado === 'ABIERTA' && onCerrarLiquidacion && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={(e) => {
                      e.stopPropagation()
                      onCerrarLiquidacion(item.id)
                    }}
                  >
                    <Lock className="mr-1 h-3 w-3" />
                    Cerrar
                  </Button>
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
