import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import type { AlumnoEstado } from '@/features/coordinacion/monitores/types'

const estadoVariant: Record<string, 'success' | 'pending' | 'error' | 'default'> = {
  'Al día': 'success',
  Atrasado: 'error',
  'Sin entregas': 'pending',
}

interface MonitorTableProps {
  data: AlumnoEstado[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
}

export function MonitorTable({ data, isLoading, error, onRetry }: MonitorTableProps) {
  const columns: ColumnDef<AlumnoEstado>[] = [
    {
      header: 'Alumno',
      cell: ({ row }) => (
        <span>
          {row.original.apellido}, {row.original.nombre}
        </span>
      ),
    },
    {
      accessorKey: 'legajo',
      header: 'Legajo',
    },
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
    },
    {
      accessorKey: 'comision',
      header: 'Comisión',
    },
    {
      accessorKey: 'regional',
      header: 'Regional',
    },
    {
      accessorKey: 'porcentaje',
      header: '%',
      cell: ({ row }) => (
        <span className="text-sm font-medium">
          {row.original.porcentaje ?? 0}%
        </span>
      ),
    },
    {
      accessorKey: 'actividades_aprobadas',
      header: 'Aprobadas',
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {row.original.actividades_aprobadas}/{row.original.total_actividades}
        </span>
      ),
    },
    {
      accessorKey: 'estado_actividad',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge variant={estadoVariant[row.original.estado_actividad] ?? 'default'}>
          {row.original.estado_actividad}
        </StatusBadge>
      ),
    },
    {
      accessorKey: 'ultima_actividad',
      header: 'Última actividad',
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {row.original.ultima_actividad ?? '—'}
        </span>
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
      searchPlaceholder="Buscar alumno..."
      emptyMessage="No se encontraron alumnos"
      emptyDescription="Ajustá los filtros o importá datos de alumnos."
    />
  )
}
