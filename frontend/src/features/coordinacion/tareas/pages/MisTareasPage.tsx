import { useState } from 'react'
import { MisTareasTable } from '@/features/coordinacion/tareas/components/MisTareasTable'
import { TareaDetailModal } from '@/features/coordinacion/tareas/components/TareaDetailModal'
import { useMisTareas, useUpdateEstadoTarea, useAddComentario } from '@/features/coordinacion/tareas/hooks/useTareas'
import { toast } from 'sonner'
import type { Tarea, EstadoTarea } from '@/features/coordinacion/tareas/types'

export default function MisTareasPage() {
  const [selectedTarea, setSelectedTarea] = useState<Tarea | null>(null)
  const { data: tareas, isLoading, error, refetch } = useMisTareas()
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
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Mis Tareas</h1>
        <p className="text-sm text-muted-foreground">
          Tareas asignadas a tu usuario
        </p>
      </div>

      <MisTareasTable
        data={tareas ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar tareas' : null}
        onRetry={refetch}
        onRowClick={setSelectedTarea}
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
