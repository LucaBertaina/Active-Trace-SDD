import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { CarreraTable } from '@/features/admin/components/CarreraTable'
import { useCarreras, useDesactivarCarrera } from '@/features/admin/hooks/useCarreras'
import { toast } from 'sonner'
import { ArrowLeft, Plus } from 'lucide-react'
import type { Carrera } from '@/features/admin/types'

export default function CarrerasListPage() {
  const navigate = useNavigate()
  const [desactivarCarrera, setDesactivarCarrera] = useState<Carrera | null>(null)
  const { data: carreras, isLoading, error, refetch } = useCarreras()
  const desactivarMutation = useDesactivarCarrera()

  const handleDesactivar = async () => {
    if (!desactivarCarrera) return
    try {
      await desactivarMutation.mutateAsync(desactivarCarrera.id)
      toast.success('Carrera desactivada correctamente')
      setDesactivarCarrera(null)
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || 'Error al desactivar carrera')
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
            <h1 className="text-2xl font-bold tracking-tight">Carreras</h1>
            <p className="text-sm text-muted-foreground">
              Gestión de carreras del tenant
            </p>
          </div>
        </div>
        <Button onClick={() => navigate('/admin/carreras/nuevo')}>
          <Plus className="mr-2 h-4 w-4" />
          Crear carrera
        </Button>
      </div>

      <CarreraTable
        data={carreras ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar carreras' : null}
        onRetry={refetch}
        onEdit={(carrera) => navigate(`/admin/carreras/${carrera.id}/editar`)}
        onDesactivar={setDesactivarCarrera}
      />

      <ConfirmDialog
        open={!!desactivarCarrera}
        onOpenChange={() => setDesactivarCarrera(null)}
        title="Desactivar carrera"
        description="¿Estás seguro de desactivar esta carrera? Los cohortes asociados podrían verse afectados."
        confirmLabel="Desactivar"
        variant="destructive"
        onConfirm={handleDesactivar}
        isLoading={desactivarMutation.isPending}
      />
    </div>
  )
}
