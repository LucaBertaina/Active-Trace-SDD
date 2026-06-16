import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { Pencil, Trash2, Eye } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Aviso } from '@/features/coordinacion/avisos/types'

const severityVariant: Record<string, 'info' | 'warning' | 'error'> = {
  info: 'info',
  warning: 'warning',
  critical: 'error',
}

interface AvisosTableProps {
  data: Aviso[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onEdit: (aviso: Aviso) => void
  onDelete: (aviso: Aviso) => void
  onToggleActivo: (aviso: Aviso) => void
  onView: (aviso: Aviso) => void
}

export function AvisosTable({
  data,
  isLoading,
  error,
  onRetry,
  onEdit,
  onDelete,
  onToggleActivo: _onToggleActivo,
  onView,
}: AvisosTableProps) {
  const columns: ColumnDef<Aviso>[] = [
    {
      accessorKey: 'titulo',
      header: 'Título',
    },
    {
      accessorKey: 'alcance',
      header: 'Alcance',
      cell: ({ row }) => (
        <Badge variant="outline">
          {row.original.alcance === 'global' ? 'Global' :
           row.original.alcance === 'materia' ? 'Por materia' : 'Por cohorte'}
        </Badge>
      ),
    },
    {
      accessorKey: 'severidad',
      header: 'Severidad',
      cell: ({ row }) => (
        <StatusBadge variant={severityVariant[row.original.severidad] ?? 'default'}>
          {row.original.severidad === 'critical' ? 'Crítica' :
           row.original.severidad === 'warning' ? 'Advertencia' : 'Info'}
        </StatusBadge>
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
      accessorKey: 'activo',
      header: 'Activo',
      cell: ({ row }) => (
        <StatusBadge variant={row.original.activo ? 'active' : 'inactive'}>
          {row.original.activo ? 'Sí' : 'No'}
        </StatusBadge>
      ),
    },
    {
      accessorKey: 'require_ack',
      header: 'Req. ACK',
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {row.original.require_ack ? 'Sí' : 'No'}
        </span>
      ),
    },
    {
      id: 'actions',
      header: 'Acciones',
      cell: ({ row }) => (
        <div className="flex items-center gap-1">
          <Button variant="ghost" size="icon" onClick={() => onView(row.original)}>
            <Eye className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="icon" onClick={() => onEdit(row.original)}>
            <Pencil className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="icon" onClick={() => onDelete(row.original)}>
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
      searchPlaceholder="Buscar avisos..."
      emptyMessage="No hay avisos"
      emptyDescription="Creá un aviso para comenzar."
    />
  )
}
