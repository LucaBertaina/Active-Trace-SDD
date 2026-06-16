import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Tarea } from '@/features/coordinacion/tareas/types'

const estadoVariant: Record<string, 'pending' | 'active' | 'success' | 'default'> = {
  Abierta: 'pending',
  En_progreso: 'active',
  Completada: 'success',
  Cancelada: 'default',
}

const estadoLabel: Record<string, string> = {
  Abierta: 'Abierta',
  En_progreso: 'En Progreso',
  Completada: 'Completada',
  Cancelada: 'Cancelada',
}

interface MisTareasTableProps {
  data: Tarea[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onRowClick?: (tarea: Tarea) => void
}

export function MisTareasTable({ data, isLoading, error, onRetry, onRowClick }: MisTareasTableProps) {
  const columns: ColumnDef<Tarea>[] = [
    {
      accessorKey: 'titulo',
      header: 'Título',
    },
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
      cell: ({ row }) => (
        <span>{row.original.materia_nombre ?? 'General'}</span>
      ),
    },
    {
      accessorKey: 'asignador_nombre',
      header: 'Asignador',
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge variant={estadoVariant[row.original.estado] ?? 'default'}>
          {estadoLabel[row.original.estado] ?? row.original.estado}
        </StatusBadge>
      ),
    },
    {
      accessorKey: 'created_at',
      header: 'Creada',
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {row.original.created_at
            ? format(new Date(row.original.created_at), 'dd/MM/yy', { locale: es })
            : '—'}
        </span>
      ),
    },
    {
      accessorKey: 'dias_transcurridos',
      header: 'Días',
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {row.original.dias_transcurridos ?? '—'}d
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
      searchPlaceholder="Buscar tareas..."
      emptyMessage="No tenés tareas asignadas"
      emptyDescription="Las tareas aparecerán aquí cuando te las asignen."
      onRowClick={onRowClick}
    />
  )
}
