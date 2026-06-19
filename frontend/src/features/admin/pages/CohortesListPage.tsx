import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { CohorteTable } from '@/features/admin/components/CohorteTable'
import { useCohortes, useDesactivarCohorte } from '@/features/admin/hooks/useCohortes'
import { useCarreras } from '@/features/admin/hooks/useCarreras'
import { toast } from 'sonner'
import { ArrowLeft, Plus } from 'lucide-react'
import type { Cohorte } from '@/features/admin/types'

export default function CohortesListPage() {
  const navigate = useNavigate()
  const [carreraFilter, setCarreraFilter] = useState('')
  const [desactivarCohorte, setDesactivarCohorte] = useState<Cohorte | null>(null)

  const { data: carreras } = useCarreras()
  const { data: cohortes, isLoading, error, refetch } = useCohortes(carreraFilter || undefined)
  const desactivarMutation = useDesactivarCohorte()

  const handleDesactivar = async () => {
    if (!desactivarCohorte) return
    try {
      await desactivarMutation.mutateAsync(desactivarCohorte.id)
      toast.success('Cohorte desactivada correctamente')
      setDesactivarCohorte(null)
    } catch {
      toast.error('Error al desactivar cohorte')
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
            <h1 className="text-2xl font-bold tracking-tight">Cohortes</h1>
            <p className="text-sm text-muted-foreground">
              Gestión de cohortes por carrera
            </p>
          </div>
        </div>
        <Button onClick={() => navigate('/admin/cohortes/nuevo')}>
          <Plus className="mr-2 h-4 w-4" />
          Crear cohorte
        </Button>
      </div>

      {/* Filter */}
      <div className="w-64">
        <Select value={carreraFilter} onValueChange={setCarreraFilter}>
          <SelectTrigger>
            <SelectValue placeholder="Todas las carreras" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">Todas las carreras</SelectItem>
            {(carreras ?? []).map((c) => (
              <SelectItem key={c.id} value={c.id}>
                {c.nombre}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <CohorteTable
        data={cohortes ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar cohortes' : null}
        onRetry={refetch}
        onEdit={(cohorte) => navigate(`/admin/cohortes/${cohorte.id}/editar`)}
        onDesactivar={setDesactivarCohorte}
      />

      <ConfirmDialog
        open={!!desactivarCohorte}
        onOpenChange={() => setDesactivarCohorte(null)}
        title="Desactivar cohorte"
        description="¿Estás seguro de desactivar esta cohorte?"
        confirmLabel="Desactivar"
        variant="destructive"
        onConfirm={handleDesactivar}
        isLoading={desactivarMutation.isPending}
      />
    </div>
  )
}
