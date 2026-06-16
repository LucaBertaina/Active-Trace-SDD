import { useState } from 'react'
import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Button } from '@/shared/components/ui/button'
import { ExternalLink, Eye } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Encuentro } from '@/features/coordinacion/encuentros/types'
import { EncuentroDetailPanel } from './EncuentroDetailPanel'

interface EncuentrosTableProps {
  data: Encuentro[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
}

export function EncuentrosTable({ data, isLoading, error, onRetry }: EncuentrosTableProps) {
  const [selectedEncuentro, setSelectedEncuentro] = useState<Encuentro | null>(null)

  const columns: ColumnDef<Encuentro>[] = [
    {
      accessorKey: 'materia_nombre',
      header: 'Materia',
    },
    {
      accessorKey: 'docente_nombre',
      header: 'Docente',
    },
    {
      accessorKey: 'fecha',
      header: 'Fecha',
      cell: ({ row }) => (
        <span className="text-sm">
          {row.original.fecha
            ? format(new Date(row.original.fecha), 'dd/MM/yy', { locale: es })
            : '—'}
        </span>
      ),
    },
    {
      accessorKey: 'horario',
      header: 'Horario',
    },
    {
      accessorKey: 'titulo',
      header: 'Título',
    },
    {
      accessorKey: 'estado',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge
          variant={
            row.original.estado === 'completado'
              ? 'success'
              : row.original.estado === 'pendiente'
                ? 'pending'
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
            onClick={() => setSelectedEncuentro(row.original)}
          >
            <Eye className="h-4 w-4" />
          </Button>
          {row.original.enlace_videoconferencia && (
            <Button
              variant="ghost"
              size="icon"
              onClick={() =>
                window.open(row.original.enlace_videoconferencia, '_blank')
              }
            >
              <ExternalLink className="h-4 w-4" />
            </Button>
          )}
        </div>
      ),
    },
  ]

  return (
    <>
      <DataTable
        columns={columns}
        data={data}
        isLoading={isLoading}
        error={error}
        onRetry={onRetry}
        searchable
        searchPlaceholder="Buscar encuentros..."
        emptyMessage="No hay encuentros"
        emptyDescription="Los encuentros aparecerán aquí una vez creados."
      />

      <EncuentroDetailPanel
        encuentro={selectedEncuentro}
        open={!!selectedEncuentro}
        onOpenChange={(open) => !open && setSelectedEncuentro(null)}
      />
    </>
  )
}
