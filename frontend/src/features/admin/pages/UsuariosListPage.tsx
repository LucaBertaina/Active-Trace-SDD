import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { UsuarioTable } from '@/features/admin/components/UsuarioTable'
import { useUsuariosList, useDesactivarUsuario } from '@/features/admin/hooks/useUsuarios'
import { toast } from 'sonner'
import { ArrowLeft, Plus, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import type { Usuario } from '@/features/admin/types'

export default function UsuariosListPage() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [estadoFilter, setEstadoFilter] = useState('')
  const [regionalFilter, setRegionalFilter] = useState('')
  const [page, setPage] = useState(1)
  const [desactivarUsuario, setDesactivarUsuario] = useState<Usuario | null>(null)
  const limit = 20

  const filters: Record<string, unknown> = { limit, offset: (page - 1) * limit }
  if (search) filters.search = search
  if (estadoFilter && estadoFilter !== '__all__') filters.estado = estadoFilter.toUpperCase()
  if (regionalFilter) filters.regional = regionalFilter

  const { data, isLoading, error, refetch } = useUsuariosList(filters)
  const desactivarMutation = useDesactivarUsuario()

  const usuarios = data ?? []
  const total = usuarios.length
  const totalPages = Math.ceil(total / limit) || 1

  const handleDesactivar = async () => {
    if (!desactivarUsuario) return
    try {
      await desactivarMutation.mutateAsync(desactivarUsuario.id)
      toast.success('Usuario desactivado correctamente')
      setDesactivarUsuario(null)
    } catch {
      toast.error('Error al desactivar usuario')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate('/admin')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Usuarios</h1>
            <p className="text-sm text-muted-foreground">
              Gestión de usuarios del tenant
            </p>
          </div>
        </div>
        <Button onClick={() => navigate('/admin/usuarios/nuevo')}>
          <Plus className="mr-2 h-4 w-4" />
          Crear usuario
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4">
        <div className="relative max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Buscar por nombre, email o legajo..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="w-72 pl-9"
          />
        </div>
        <Select value={estadoFilter} onValueChange={(v) => { setEstadoFilter(v); setPage(1) }}>
          <SelectTrigger className="w-36">
            <SelectValue placeholder="Estado" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">Todos</SelectItem>
            <SelectItem value="activo">Activo</SelectItem>
            <SelectItem value="inactivo">Inactivo</SelectItem>
          </SelectContent>
        </Select>
        <Input
          placeholder="Regional"
          value={regionalFilter}
          onChange={(e) => { setRegionalFilter(e.target.value); setPage(1) }}
          className="w-40"
        />
      </div>

      <UsuarioTable
        data={usuarios}
        total={total}
        isLoading={isLoading}
        error={error ? 'Error al cargar usuarios' : null}
        onRetry={refetch}
        onEdit={(usuario) => navigate(`/admin/usuarios/${usuario.id}/editar`)}
        onDesactivar={setDesactivarUsuario}
      />

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Página {page} de {totalPages} ({total} registros)
          </p>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1}>
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page >= totalPages}>
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={!!desactivarUsuario}
        onOpenChange={() => setDesactivarUsuario(null)}
        title="Desactivar usuario"
        description="¿Estás seguro de desactivar este usuario? Podrá reactivarse después."
        confirmLabel="Desactivar"
        variant="destructive"
        onConfirm={handleDesactivar}
        isLoading={desactivarMutation.isPending}
      />
    </div>
  )
}
