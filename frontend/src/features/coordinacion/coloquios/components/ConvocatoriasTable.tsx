import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Button } from '@/shared/components/ui/button'
import { Pencil, Trash2, Upload } from 'lucide-react'
import type { Convocatoria } from '@/features/coordinacion/coloquios/types'

interface ConvocatoriasTableProps {
  data: Convocatoria[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onEdit: (convocatoria: Convocatoria) => void
  onDelete: (convocatoria: Convocatoria) => void
  onImport: (convocatoria: Convocatoria) => void
}

export function ConvocatoriasTable({
  data,
  isLoading,
  error,
  onRetry,
  onEdit,
  onDelete,
  onImport,
}: ConvocatoriasTableProps) {
  const columns: ColumnDef<Convocatoria>[] = [
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
    },
    {
      accessorKey: 'nombre_instancia',
      header: 'Instancia',
    },
    {
      header: 'Días',
      cell: ({ row }) => (
        <span className="text-sm">
          {row.original.dias_disponibles?.length ?? 0}
        </span>
      ),
    },
    {
      accessorKey: 'alumnos_convocados',
      header: 'Convocados',
    },
    {
      accessorKey: 'reservas_activas',
      header: 'Reservas',
    },
    {
      accessorKey: 'cupos_libres',
      header: 'Cupos libres',
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge
          variant={
            row.original.estado === 'activa'
              ? 'active'
              : row.original.estado === 'cerrada'
                ? 'inactive'
                : 'default'
          }
        >
          {row.original.estado}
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
            onClick={() => onEdit(row.original)}
            title="Editar"
          >
            <Pencil className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onImport(row.original)}
            title="Importar alumnos"
          >
            <Upload className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onDelete(row.original)}
            title="Cerrar convocatoria"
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
      searchPlaceholder="Buscar convocatorias..."
      emptyMessage="No hay convocatorias"
      emptyDescription="Creá una convocatoria para comenzar."
    />
  )
}
