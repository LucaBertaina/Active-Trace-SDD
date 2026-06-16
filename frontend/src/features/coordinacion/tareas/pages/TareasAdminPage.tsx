import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Plus } from 'lucide-react'
import { TareasAdminTable } from '@/features/coordinacion/tareas/components/TareasAdminTable'
import { TareaDetailModal } from '@/features/coordinacion/tareas/components/TareaDetailModal'
import { useTareasAdmin, useUpdateEstadoTarea, useAddComentario } from '@/features/coordinacion/tareas/hooks/useTareas'
import { toast } from 'sonner'
import type { Tarea, EstadoTarea } from '@/features/coordinacion/tareas/types'

export default function TareasAdminPage() {
  const navigate = useNavigate()
  const [selectedTarea, setSelectedTarea] = useState<Tarea | null>(null)
  const { data: tareas, isLoading, error, refetch } = useTareasAdmin()
  const updateEstadoMutation = useUpdateEstadoTarea()
  const addComentarioMutation = useAddComentario()

  const handleUpdateEstado = async (estado: EstadoTarea) => {
    if (!selectedTarea) return
    try {
      await updateEstadoMutation.mutateAsync({ id: selectedTarea.id, estado })
      toast.success('Estado actualizado')
      setSelectedTarea(null)
    } catch {
      toast.error('Error al actualizar estado')
    }
  }

  const handleAddComentario = async (contenido: string) => {
    if (!selectedTarea) return
    await addComentarioMutation.mutateAsync({
      tareaId: selectedTarea.id,
      contenido,
    })
  }

  const handleDelegate = () => {
    toast.info('Funcionalidad de delegación próximamente')
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Administración de Tareas</h1>
          <p className="text-sm text-muted-foreground">
            Gestioná todas las tareas del tenant
          </p>
        </div>
        <Button onClick={() => navigate('/coordinacion/tareas/crear')}>
          <Plus className="mr-2 h-4 w-4" />
          Nueva tarea
        </Button>
      </div>

      <TareasAdminTable
        data={tareas ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar tareas' : null}
        onRetry={refetch}
        onViewDetail={setSelectedTarea}
        onDelegate={handleDelegate}
      />

      <TareaDetailModal
        tarea={selectedTarea}
        open={!!selectedTarea}
        onOpenChange={(open) => !open && setSelectedTarea(null)}
        onUpdateEstado={handleUpdateEstado}
        onAddComentario={handleAddComentario}
        onDelegate={handleDelegate}
        isUpdatingEstado={updateEstadoMutation.isPending}
        isAddingComentario={addComentarioMutation.isPending}
      />
    </div>
  )
}
