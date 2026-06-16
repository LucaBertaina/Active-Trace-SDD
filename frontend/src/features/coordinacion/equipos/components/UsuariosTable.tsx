import type { ColumnDef } from '@tanstack/react-table'
import { DataTable } from '@/shared/components/ui/DataTable'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { Pencil, UserX, UserCheck } from 'lucide-react'
import type { UsuarioDocente } from '@/features/coordinacion/equipos/types'

interface UsuariosTableProps {
  data: UsuarioDocente[]
  isLoading?: boolean
  error?: string | null
  onRetry?: () => void
  onEdit: (usuario: UsuarioDocente) => void
  onToggleActivo: (usuario: UsuarioDocente) => void
}

export function UsuariosTable({
  data,
  isLoading,
  error,
  onRetry,
  onEdit,
  onToggleActivo,
}: UsuariosTableProps) {
  const columns: ColumnDef<UsuarioDocente>[] = [
    {
      header: 'Nombre',
      cell: ({ row }) => (
        <span>
          {row.original.apellido}, {row.original.nombre}
        </span>
      ),
    },
    {
      accessorKey: 'email',
      header: 'Email',
    },
    {
      accessorKey: 'regional',
      header: 'Regional',
    },
    {
      accessorKey: 'rol',
      header: 'Rol',
      cell: ({ row }) => (
        <Badge variant="outline">{row.original.rol}</Badge>
      ),
    },
    {
      accessorKey: 'activo',
      header: 'Estado',
      cell: ({ row }) => (
        <StatusBadge variant={row.original.activo ? 'active' : 'inactive'}>
          {row.original.activo ? 'Activo' : 'Inactivo'}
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
          >
            <Pencil className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onToggleActivo(row.original)}
          >
            {row.original.activo ? (
              <UserX className="h-4 w-4 text-destructive" />
            ) : (
              <UserCheck className="h-4 w-4 text-green-600" />
            )}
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
      searchPlaceholder="Buscar usuario..."
      emptyMessage="No hay usuarios docentes"
      emptyDescription="Crea un nuevo usuario para comenzar."
    />
  )
}
