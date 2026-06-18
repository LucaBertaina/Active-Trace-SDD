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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { Spinner } from '@/shared/components/Spinner'
import { useCohorte, useCrearCohorte, useActualizarCohorte } from '@/features/admin/hooks/useCohortes'
import { useCarreras } from '@/features/admin/hooks/useCarreras'
import { toast } from 'sonner'
import { ArrowLeft } from 'lucide-react'

const cohorteSchema = z.object({
  nombre: z.string().min(1, 'Requerido').max(200),
  carrera_id: z.string().min(1, 'Requerido'),
})

type CohorteFormValues = z.infer<typeof cohorteSchema>

export default function CohorteFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = !!id

  const { data: cohorte, isLoading: loadingCohorte } = useCohorte(id ?? '')
  const { data: carreras, isLoading: loadingCarreras } = useCarreras()
  const crearMutation = useCrearCohorte()
  const actualizarMutation = useActualizarCohorte()

  const form = useForm<CohorteFormValues>({
    resolver: zodResolver(cohorteSchema),
    defaultValues: {
      nombre: '',
      carrera_id: '',
    },
    values: cohorte ? {
      nombre: cohorte.nombre,
      carrera_id: cohorte.carrera_id,
    } : undefined,
  })

  const handleSubmit = async (data: CohorteFormValues) => {
    try {
      if (isEditing && id) {
        await actualizarMutation.mutateAsync({ id, data })
        toast.success('Cohorte actualizada correctamente')
      } else {
        await crearMutation.mutateAsync(data)
        toast.success('Cohorte creada correctamente')
      }
      navigate('/admin/cohortes')
    } catch {
      toast.error(isEditing ? 'Error al actualizar' : 'Error al crear')
    }
  }

  if (isEditing && loadingCohorte) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/admin/cohortes')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {isEditing ? 'Editar cohorte' : 'Nueva cohorte'}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isEditing ? 'Modificá los datos de la cohorte' : 'Creá una nueva cohorte'}
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEditing ? 'Editar' : 'Crear'} cohorte</CardTitle>
          <CardDescription>Completá todos los campos requeridos</CardDescription>
        </CardHeader>
        <CardContent>
          <Form {...form}>
            <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
              <FormField
                control={form.control}
                name="nombre"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Nombre</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: 2024 - 1C" maxLength={200} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="carrera_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Carrera</FormLabel>
                    <Select
                      onValueChange={field.onChange}
                      value={field.value}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar carrera" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {loadingCarreras ? (
                          <SelectItem value="__loading__" disabled>Cargando...</SelectItem>
                        ) : (
                          (carreras ?? []).map((c) => (
                            <SelectItem key={c.id} value={c.id}>
                              {c.nombre}
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <div className="flex gap-4">
                <Button type="submit" disabled={crearMutation.isPending || actualizarMutation.isPending}>
                  {isEditing ? 'Actualizar' : 'Crear'} cohorte
                </Button>
                <Button variant="outline" type="button" onClick={() => navigate('/admin/cohortes')}>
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
