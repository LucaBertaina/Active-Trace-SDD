import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { MateriaTable } from '@/features/admin/components/MateriaTable'
import { useMaterias, useDesactivarMateria } from '@/features/admin/hooks/useMaterias'
import { toast } from 'sonner'
import { ArrowLeft, Plus } from 'lucide-react'
import type { Materia } from '@/features/admin/types'

export default function MateriasListPage() {
  const navigate = useNavigate()
  const [desactivarMateria, setDesactivarMateria] = useState<Materia | null>(null)
  const { data: materias, isLoading, error, refetch } = useMaterias()
  const desactivarMutation = useDesactivarMateria()

  const handleDesactivar = async () => {
    if (!desactivarMateria) return
    try {
      await desactivarMutation.mutateAsync(desactivarMateria.id)
      toast.success('Materia desactivada correctamente')
      setDesactivarMateria(null)
    } catch {
      toast.error('Error al desactivar materia')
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
            <h1 className="text-2xl font-bold tracking-tight">Materias</h1>
            <p className="text-sm text-muted-foreground">
              Catálogo de materias del tenant
            </p>
          </div>
        </div>
        <Button onClick={() => navigate('/admin/materias/nuevo')}>
          <Plus className="mr-2 h-4 w-4" />
          Crear materia
        </Button>
      </div>

      <MateriaTable
        data={materias ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar materias' : null}
        onRetry={refetch}
        onEdit={(materia) => navigate(`/admin/materias/${materia.id}/editar`)}
        onDesactivar={setDesactivarMateria}
      />

      <ConfirmDialog
        open={!!desactivarMateria}
        onOpenChange={() => setDesactivarMateria(null)}
        title="Desactivar materia"
        description="¿Estás seguro de desactivar esta materia?"
        confirmLabel="Desactivar"
        variant="destructive"
        onConfirm={handleDesactivar}
        isLoading={desactivarMutation.isPending}
      />
    </div>
  )
}
