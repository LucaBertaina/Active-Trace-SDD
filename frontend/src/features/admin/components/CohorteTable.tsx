import { Button } from '@/shared/components/ui/button'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import { Pencil, Trash2 } from 'lucide-react'
import type { Cohorte } from '@/features/admin/types'

interface CohorteTableProps {
  data: Cohorte[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
  onEdit: (cohorte: Cohorte) => void
  onDesactivar: (cohorte: Cohorte) => void
}

export function CohorteTable({ data, isLoading, error, onRetry, onEdit, onDesactivar }: CohorteTableProps) {
  if (isLoading) return <Spinner variant="full-page" size="lg" />
  if (error) {
    return (
      <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
        <p className="text-sm text-destructive">{error}</p>
        {onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Reintentar</Button>}
      </div>
    )
  }
  if (data.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-center">
        <p className="text-sm text-muted-foreground">No hay cohortes registradas</p>
      </div>
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Nombre</TableHead>
            <TableHead>Carrera</TableHead>
            <TableHead>Estado</TableHead>
            <TableHead>Creación</TableHead>
            <TableHead className="text-right">Acciones</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((cohorte) => (
            <TableRow key={cohorte.id}>
              <TableCell className="font-medium">{cohorte.nombre}</TableCell>
              <TableCell>{cohorte.carrera_nombre || '—'}</TableCell>
              <TableCell>
                <StatusBadge variant={cohorte.activo ? 'active' : 'inactive'}>
                  {cohorte.activo ? 'ACTIVO' : 'INACTIVO'}
                </StatusBadge>
              </TableCell>
              <TableCell>{new Date(cohorte.created_at).toLocaleDateString('es-AR')}</TableCell>
              <TableCell className="text-right">
                <Button variant="ghost" size="icon" onClick={() => onEdit(cohorte)}>
                  <Pencil className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="icon" onClick={() => onDesactivar(cohorte)}>
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
