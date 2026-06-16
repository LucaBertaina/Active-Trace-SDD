import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { TareaForm, type TareaFormValues } from '@/features/coordinacion/tareas/components/TareaForm'
import { useCreateTarea } from '@/features/coordinacion/tareas/hooks/useTareas'
import { useUsuariosDocentes } from '@/features/coordinacion/equipos/hooks/useUsuariosDocentes'
import { toast } from 'sonner'

const MOCK_MATERIAS = [
  { id: 'mat-1', nombre: 'Matemática I' },
  { id: 'mat-2', nombre: 'Programación II' },
]

export default function CrearTareaPage() {
  const navigate = useNavigate()
  const { data: docentes } = useUsuariosDocentes()
  const createMutation = useCreateTarea()

  const handleSubmit = async (data: TareaFormValues) => {
    try {
      await createMutation.mutateAsync(data)
      toast.success('Tarea creada correctamente')
      navigate('/coordinacion/tareas/admin')
    } catch {
      toast.error('Error al crear la tarea')
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Nueva Tarea</h1>
        <p className="text-sm text-muted-foreground">
          Creá una tarea y asignala a un docente
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Crear tarea interna</CardTitle>
          <CardDescription>
            Completá los campos para asignar una nueva tarea
          </CardDescription>
        </CardHeader>
        <CardContent>
          <TareaForm
            docentes={docentes?.map((d) => ({ id: d.id, nombre: d.nombre, apellido: d.apellido })) ?? []}
            materias={MOCK_MATERIAS}
            onSubmit={handleSubmit}
            isSubmitting={createMutation.isPending}
          />
        </CardContent>
      </Card>
    </div>
  )
}
