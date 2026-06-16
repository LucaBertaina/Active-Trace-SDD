import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { CalendarClock, Trash2 } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { EquipoAsignacion } from '@/features/coordinacion/equipos/types'

interface AsignacionesTableProps {
  data: EquipoAsignacion[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onEditVigencia: (asignacion: EquipoAsignacion) => void
  onDelete: (asignacion: EquipoAsignacion) => void
}

export function AsignacionesTable({
  data,
  isLoading,
  error,
  onRetry,
  onEditVigencia,
  onDelete,
}: AsignacionesTableProps) {
  const columns: ColumnDef<EquipoAsignacion>[] = [
    {
      header: 'Docente',
      cell: ({ row }) => (
        <span>
          {row.original.docente_apellido}, {row.original.docente_nombre}
        </span>
      ),
    },
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
    },
    {
      accessorKey: 'carrera',
      header: 'Carrera',
    },
    {
      accessorKey: 'cohorte',
      header: 'Cohorte',
    },
    {
      accessorKey: 'rol',
      header: 'Rol',
      cell: ({ row }) => (
        <Badge variant="outline">{row.original.rol}</Badge>
      ),
    },
    {
      id: 'vigencia',
      header: 'Vigencia',
      cell: ({ row }) => {
        const desde = row.original.vigencia_desde
          ? format(new Date(row.original.vigencia_desde), 'dd/MM/yy', { locale: es })
          : '—'
        const hasta = row.original.vigencia_hasta
          ? format(new Date(row.original.vigencia_hasta), 'dd/MM/yy', { locale: es })
          : '—'
        return (
          <span className="text-sm text-muted-foreground">
            {desde} - {hasta}
          </span>
        )
      },
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge
          variant={row.original.estado === 'activo' ? 'active' : 'inactive'}
        >
          {row.original.estado === 'activo' ? 'Activo' : 'Inactivo'}
        </StatusBadge>
      ),
    },
    {
      id: 'actions',
      header: 'Acciones',
      cell: ({ row }) => (
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onEditVigencia(row.original)}
            title="Editar vigencia"
          >
            <CalendarClock className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onDelete(row.original)}
            title="Eliminar asignación"
          >
            <Trash2 className="h-4 w-4 text-destructive" />
          </Button>
        </div>
      ),
    },
  ]

  return (
    <DataTable
      columns={columns}
      data={data}
      isLoading={isLoading}
      error={error}
      onRetry={onRetry}
      searchable
      searchPlaceholder="Buscar por docente o materia..."
      emptyMessage="No hay asignaciones"
      emptyDescription="Las asignaciones aparecerán aquí una vez creadas."
    />
  )
}
