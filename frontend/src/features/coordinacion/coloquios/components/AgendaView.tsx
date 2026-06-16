import { DataTable } from '@/shared/components/ui/DataTable'
import type { ColumnDef } from '@tanstack/react-table'
import type { Reserva } from '@/features/coordinacion/coloquios/types'

interface AgendaViewProps {
  data: Reserva[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
}

export function AgendaView({ data, isLoading, error, onRetry }: AgendaViewProps) {
  const columns: ColumnDef<Reserva>[] = [
    {
      accessorKey: 'alumno_nombre',
      header: 'Alumno',
    },
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
    },
    {
      accessorKey: 'convocatoria_nombre',
      header: 'Convocatoria',
    },
    {
      accessorKey: 'dia',
      header: 'Día',
    },
    {
      accessorKey: 'horario',
      header: 'Horario',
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
      searchPlaceholder="Buscar en agenda..."
      emptyMessage="No hay reservas activas"
      emptyDescription="Las reservas aparecerán aquí cuando los alumnos se inscriban."
    />
  )
}
