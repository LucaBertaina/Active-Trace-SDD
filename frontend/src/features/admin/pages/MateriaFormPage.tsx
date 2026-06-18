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
import { useMateria, useCrearMateria, useActualizarMateria } from '@/features/admin/hooks/useMaterias'
import { toast } from 'sonner'
import { ArrowLeft } from 'lucide-react'

const materiaSchema = z.object({
  codigo: z.string().min(1, 'Requerido').max(20),
  nombre: z.string().min(1, 'Requerido').max(200),
  descripcion: z.string().max(500).optional(),
})

type MateriaFormValues = z.infer<typeof materiaSchema>

export default function MateriaFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = !!id

  const { data: materia, isLoading: loadingMateria } = useMateria(id ?? '')
  const crearMutation = useCrearMateria()
  const actualizarMutation = useActualizarMateria()

  const form = useForm<MateriaFormValues>({
    resolver: zodResolver(materiaSchema),
    defaultValues: {
      codigo: '',
      nombre: '',
      descripcion: '',
    },
    values: materia ? {
      codigo: materia.codigo,
      nombre: materia.nombre,
      descripcion: materia.descripcion ?? '',
    } : undefined,
  })

  const handleSubmit = async (data: MateriaFormValues) => {
    try {
      if (isEditing && id) {
        await actualizarMutation.mutateAsync({ id, data })
        toast.success('Materia actualizada correctamente')
      } else {
        await crearMutation.mutateAsync(data)
        toast.success('Materia creada correctamente')
      }
      navigate('/admin/materias')
    } catch {
      toast.error(isEditing ? 'Error al actualizar' : 'Error al crear')
    }
  }

  if (isEditing && loadingMateria) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/admin/materias')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {isEditing ? 'Editar materia' : 'Nueva materia'}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isEditing ? 'Modificá los datos de la materia' : 'Creá una nueva materia'}
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEditing ? 'Editar' : 'Crear'} materia</CardTitle>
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
                      <Input placeholder="Ej: MAT-101" maxLength={20} {...field} />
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
                      <Input placeholder="Ej: Matemática I" maxLength={200} {...field} />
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
                      <Textarea placeholder="Descripción de la materia" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <div className="flex gap-4">
                <Button type="submit" disabled={crearMutation.isPending || actualizarMutation.isPending}>
                  {isEditing ? 'Actualizar' : 'Crear'} materia
                </Button>
                <Button variant="outline" type="button" onClick={() => navigate('/admin/materias')}>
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
