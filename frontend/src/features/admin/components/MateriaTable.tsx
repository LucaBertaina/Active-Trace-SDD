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
import type { Materia } from '@/features/admin/types'

interface MateriaTableProps {
  data: Materia[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
  onEdit: (materia: Materia) => void
  onDesactivar: (materia: Materia) => void
}

export function MateriaTable({ data, isLoading, error, onRetry, onEdit, onDesactivar }: MateriaTableProps) {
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
        <p className="text-sm text-muted-foreground">No hay materias registradas</p>
      </div>
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Código</TableHead>
            <TableHead>Nombre</TableHead>
            <TableHead>Descripción</TableHead>
            <TableHead>Estado</TableHead>
            <TableHead className="text-right">Acciones</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((materia) => (
            <TableRow key={materia.id}>
              <TableCell className="font-mono text-sm">{materia.codigo}</TableCell>
              <TableCell className="font-medium">{materia.nombre}</TableCell>
              <TableCell className="text-muted-foreground">{materia.descripcion || '—'}</TableCell>
              <TableCell>
                <StatusBadge variant={materia.activa ? 'active' : 'inactive'}>
                  {materia.activa ? 'ACTIVA' : 'INACTIVA'}
                </StatusBadge>
              </TableCell>
              <TableCell className="text-right">
                <Button variant="ghost" size="icon" onClick={() => onEdit(materia)}>
                  <Pencil className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="icon" onClick={() => onDesactivar(materia)}>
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
