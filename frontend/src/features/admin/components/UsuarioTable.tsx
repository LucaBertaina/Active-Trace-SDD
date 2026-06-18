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
import { Pencil, XCircle } from 'lucide-react'
import type { Usuario } from '@/features/admin/types'

interface UsuarioTableProps {
  data: Usuario[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
  onEdit: (usuario: Usuario) => void
  onDesactivar: (usuario: Usuario) => void
  total?: number
}

export function UsuarioTable({ data, isLoading, error, onRetry, onEdit, onDesactivar, total }: UsuarioTableProps) {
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
        <p className="text-sm text-muted-foreground">No hay usuarios registrados</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {total !== undefined && (
        <p className="text-sm text-muted-foreground">{total} usuarios en total</p>
      )}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nombre</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Legajo</TableHead>
              <TableHead>Regional</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.map((usuario) => (
              <TableRow key={usuario.id}>
                <TableCell className="font-medium">
                  {usuario.apellidos}, {usuario.nombre}
                </TableCell>
                <TableCell>{usuario.email}</TableCell>
                <TableCell className="font-mono text-sm">{usuario.legajo || '—'}</TableCell>
                <TableCell>{usuario.regional || '—'}</TableCell>
                <TableCell>
                  <StatusBadge variant={usuario.is_active ? 'active' : 'inactive'}>
                    {usuario.is_active ? 'ACTIVO' : 'INACTIVO'}
                  </StatusBadge>
                </TableCell>
                <TableCell className="text-right">
                  <Button variant="ghost" size="icon" onClick={() => onEdit(usuario)}>
                    <Pencil className="h-4 w-4" />
                  </Button>
                  {usuario.is_active && (
                    <Button variant="ghost" size="icon" onClick={() => onDesactivar(usuario)}>
                      <XCircle className="h-4 w-4 text-destructive" />
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}
