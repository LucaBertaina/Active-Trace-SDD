import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Button } from '@/shared/components/ui/button'
import { MessageSquare, UserCog } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Tarea } from '@/features/coordinacion/tareas/types'

const estadoVariant: Record<string, 'pending' | 'active' | 'success' | 'default'> = {
  Abierta: 'pending',
  En_progreso: 'active',
  Completada: 'success',
  Cancelada: 'default',
}

interface TareasAdminTableProps {
  data: Tarea[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onViewDetail: (tarea: Tarea) => void
  onDelegate: (tarea: Tarea) => void
}

export function TareasAdminTable({
  data,
  isLoading,
  error,
  onRetry,
  onViewDetail,
  onDelegate,
}: TareasAdminTableProps) {
  const columns: ColumnDef<Tarea>[] = [
    {
      accessorKey: 'titulo',
      header: 'Título',
    },
    {
      header: 'Docente',
      cell: ({ row }) => (
        <span>{row.original.docente_asignado_nombre}</span>
      ),
    },
    {
      accessorKey: 'asignador_nombre',
      header: 'Asignador',
    },
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
      cell: ({ row }) => (
        <span>{row.original.materia_nombre ?? 'General'}</span>
      ),
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge variant={estadoVariant[row.original.estado] ?? 'default'}>
          {row.original.estado === 'En_progreso' ? 'En Progreso' : row.original.estado}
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
      id: 'actions',
      header: 'Acciones',
      cell: ({ row }) => (
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onViewDetail(row.original)}
            title="Ver detalle"
          >
            <MessageSquare className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onDelegate(row.original)}
            title="Delegar"
          >
            <UserCog className="h-4 w-4" />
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
      searchPlaceholder="Buscar tareas..."
      emptyMessage="No hay tareas"
      emptyDescription="Las tareas aparecerán aquí cuando se creen."
    />
  )
}
