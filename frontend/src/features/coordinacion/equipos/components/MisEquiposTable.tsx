import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { EquipoAsignacion } from '@/features/coordinacion/equipos/types'

const columns: ColumnDef<EquipoAsignacion>[] = [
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
]

interface MisEquiposTableProps {
  data: EquipoAsignacion[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
}

export function MisEquiposTable({ data, isLoading, error, onRetry }: MisEquiposTableProps) {
  return (
    <DataTable
      columns={columns}
      data={data}
      isLoading={isLoading}
      error={error}
      onRetry={onRetry}
      searchable
      searchPlaceholder="Buscar por materia..."
      emptyMessage="No tienes equipos asignados"
      emptyDescription="Cuando te asignen a una comisión, aparecerá aquí."
    />
  )
}
