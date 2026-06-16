import { useNavigate, useParams } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { AvisoForm, type AvisoFormValues } from '@/features/coordinacion/avisos/components/AvisoForm'
import { useAviso, useCreateAviso, useUpdateAviso } from '@/features/coordinacion/avisos/hooks/useAvisos'
import { Spinner } from '@/shared/components/Spinner'
import { toast } from 'sonner'

export default function AvisoFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = !!id

  const { data: aviso, isLoading: loadingAviso } = useAviso(id ?? '')
  const createMutation = useCreateAviso()
  const updateMutation = useUpdateAviso()

  const handleSubmit = async (data: AvisoFormValues) => {
    try {
      if (isEditing && id) {
        await updateMutation.mutateAsync({ id, data })
        toast.success('Aviso actualizado correctamente')
      } else {
        await createMutation.mutateAsync(data)
        toast.success('Aviso creado correctamente')
      }
      navigate('/coordinacion/avisos')
    } catch {
      toast.error(isEditing ? 'Error al actualizar aviso' : 'Error al crear aviso')
    }
  }

  if (isEditing && loadingAviso) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          {isEditing ? 'Editar aviso' : 'Nuevo aviso'}
        </h1>
        <p className="text-sm text-muted-foreground">
          {isEditing ? 'Modificá los datos del aviso' : 'Creá un nuevo aviso del sistema'}
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEditing ? 'Editar' : 'Publicar'} aviso</CardTitle>
          <CardDescription>
            Completá todos los campos requeridos
          </CardDescription>
        </CardHeader>
        <CardContent>
          <AvisoForm
            aviso={aviso ?? undefined}
            onSubmit={handleSubmit}
            isSubmitting={createMutation.isPending || updateMutation.isPending}
          />
        </CardContent>
      </Card>
    </div>
  )
}
