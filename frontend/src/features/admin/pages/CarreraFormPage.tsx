import { useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Button } from '@/shared/components/ui/button'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/shared/components/ui/form'
import { Input } from '@/shared/components/ui/input'
import { Textarea } from '@/shared/components/ui/textarea'
import { Spinner } from '@/shared/components/Spinner'
import { useCarrera, useCrearCarrera, useActualizarCarrera } from '@/features/admin/hooks/useCarreras'
import { toast } from 'sonner'
import { ArrowLeft } from 'lucide-react'

const carreraSchema = z.object({
  codigo: z.string().min(1, 'Requerido').max(20, 'Máximo 20 caracteres'),
  nombre: z.string().min(1, 'Requerido').max(200, 'Máximo 200 caracteres'),
  descripcion: z.string().max(500).optional(),
})

type CarreraFormValues = z.infer<typeof carreraSchema>

export default function CarreraFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = !!id

  const { data: carrera, isLoading: loadingCarrera } = useCarrera(id ?? '')
  const crearMutation = useCrearCarrera()
  const actualizarMutation = useActualizarCarrera()

  const form = useForm<CarreraFormValues>({
    resolver: zodResolver(carreraSchema),
    defaultValues: {
      codigo: '',
      nombre: '',
      descripcion: '',
    },
    values: carrera ? {
      codigo: carrera.codigo,
      nombre: carrera.nombre,
      descripcion: carrera.descripcion ?? '',
    } : undefined,
  })

  const handleSubmit = async (data: CarreraFormValues) => {
    try {
      if (isEditing && id) {
        await actualizarMutation.mutateAsync({ id, data })
        toast.success('Carrera actualizada correctamente')
      } else {
        await crearMutation.mutateAsync(data)
        toast.success('Carrera creada correctamente')
      }
      navigate('/admin/carreras')
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || (isEditing ? 'Error al actualizar' : 'Error al crear'))
    }
  }

  if (isEditing && loadingCarrera) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/admin/carreras')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {isEditing ? 'Editar carrera' : 'Nueva carrera'}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isEditing ? 'Modificá los datos de la carrera' : 'Creá una nueva carrera'}
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEditing ? 'Editar' : 'Crear'} carrera</CardTitle>
          <CardDescription>Completá todos los campos requeridos</CardDescription>
        </CardHeader>
        <CardContent>
          <Form {...form}>
            <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
              <FormField
                control={form.control}
                name="codigo"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Código</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: ING-2024" maxLength={20} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="nombre"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Nombre</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: Ingeniería en Sistemas" maxLength={200} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="descripcion"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Descripción (opcional)</FormLabel>
                    <FormControl>
                      <Textarea placeholder="Descripción de la carrera" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <div className="flex gap-4">
                <Button type="submit" disabled={crearMutation.isPending || actualizarMutation.isPending}>
                  {isEditing ? 'Actualizar' : 'Crear'} carrera
                </Button>
                <Button variant="outline" type="button" onClick={() => navigate('/admin/carreras')}>
                  Cancelar
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  )
}
