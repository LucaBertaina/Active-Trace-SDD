import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Plus } from 'lucide-react'
import { AvisosTable } from '@/features/coordinacion/avisos/components/AvisosTable'
import { AvisoDetailDrawer } from '@/features/coordinacion/avisos/components/AvisoDetailDrawer'
import { useAvisos, useDeleteAviso, useToggleAvisoActivo } from '@/features/coordinacion/avisos/hooks/useAvisos'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { toast } from 'sonner'
import type { Aviso } from '@/features/coordinacion/avisos/types'

export default function AvisosListPage() {
  const navigate = useNavigate()
  const [viewAviso, setViewAviso] = useState<Aviso | null>(null)
  const [deleteAviso, setDeleteAviso] = useState<Aviso | null>(null)

  const { data: avisos, isLoading, error, refetch } = useAvisos()
  const deleteMutation = useDeleteAviso()
  const toggleMutation = useToggleAvisoActivo()

  const handleDelete = async () => {
    if (!deleteAviso) return
    try {
      await deleteMutation.mutateAsync(deleteAviso.id)
      toast.success('Aviso eliminado correctamente')
      setDeleteAviso(null)
    } catch {
      toast.error('Error al eliminar el aviso')
    }
  }

  const handleToggleActivo = async (aviso: Aviso) => {
    try {
      await toggleMutation.mutateAsync({ id: aviso.id, activo: !aviso.activo })
      toast.success(`Aviso ${aviso.activo ? 'desactivado' : 'activado'}`)
    } catch {
      toast.error('Error al cambiar estado del aviso')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Avisos del Sistema</h1>
          <p className="text-sm text-muted-foreground">
            Gestioná las comunicaciones con usuarios del sistema
          </p>
        </div>
        <Button onClick={() => navigate('/coordinacion/avisos/nuevo')}>
          <Plus className="mr-2 h-4 w-4" />
          Nuevo aviso
        </Button>
      </div>

      <AvisosTable
        data={avisos ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar avisos' : null}
        onRetry={refetch}
        onEdit={(aviso) => navigate(`/coordinacion/avisos/${aviso.id}/editar`)}
        onDelete={setDeleteAviso}
        onToggleActivo={handleToggleActivo}
        onView={setViewAviso}
      />

      <AvisoDetailDrawer
        aviso={viewAviso}
        open={!!viewAviso}
        onOpenChange={(open) => !open && setViewAviso(null)}
      />

      <ConfirmDialog
        open={!!deleteAviso}
        onOpenChange={() => setDeleteAviso(null)}
        title="Eliminar aviso"
        description="¿Estás seguro de eliminar este aviso? La acción no se puede deshacer."
        confirmLabel="Eliminar"
        variant="destructive"
        onConfirm={handleDelete}
        isLoading={deleteMutation.isPending}
      />
    </div>
  )
}
