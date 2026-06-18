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
import { Spinner } from '@/shared/components/Spinner'
import { useUsuarioDetail, useCrearUsuario, useActualizarUsuario } from '@/features/admin/hooks/useUsuarios'
import { toast } from 'sonner'
import { ArrowLeft } from 'lucide-react'

const usuarioSchema = z.object({
  nombre: z.string().min(1, 'Requerido').max(100),
  apellidos: z.string().min(1, 'Requerido').max(100),
  email: z.string().email('Email inválido'),
  password: z.string().min(8, 'Mínimo 8 caracteres').optional().or(z.literal('')),
  legajo: z.string().max(50).optional().or(z.literal('')),
  dni: z.string().max(20).optional().or(z.literal('')),
  cuil: z.string().max(20).optional().or(z.literal('')),
  cbu: z.string().max(22).optional().or(z.literal('')),
  regional: z.string().max(100).optional().or(z.literal('')),
})

type UsuarioFormValues = z.infer<typeof usuarioSchema>

export default function UsuarioFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEditing = !!id

  const { data: usuario, isLoading: loadingUsuario } = useUsuarioDetail(id ?? '')
  const crearMutation = useCrearUsuario()
  const actualizarMutation = useActualizarUsuario()

  const form = useForm<UsuarioFormValues>({
    resolver: zodResolver(usuarioSchema),
    defaultValues: {
      nombre: '',
      apellidos: '',
      email: '',
      password: '',
      legajo: '',
      dni: '',
      cuil: '',
      cbu: '',
      regional: '',
    },
    values: usuario ? {
      nombre: usuario.nombre,
      apellidos: usuario.apellidos,
      email: usuario.email,
      password: '',
      legajo: usuario.legajo ?? '',
      regional: usuario.regional ?? '',
      dni: '',
      cuil: '',
      cbu: '',
    } : undefined,
  })

  const handleSubmit = async (data: UsuarioFormValues) => {
    try {
      const payload = {
        ...data,
        password: data.password || undefined,
        legajo: data.legajo || undefined,
        dni: data.dni || undefined,
        cuil: data.cuil || undefined,
        cbu: data.cbu || undefined,
        regional: data.regional || undefined,
      }

      if (isEditing && id) {
        const { password, ...updateData } = payload
        await actualizarMutation.mutateAsync({
          id,
          data: password ? { ...updateData, password } : updateData,
        })
        toast.success('Usuario actualizado correctamente')
      } else {
        if (!data.password) {
          toast.error('La contraseña es requerida para crear un usuario')
          return
        }
        await crearMutation.mutateAsync(payload)
        toast.success('Usuario creado correctamente')
      }
      navigate('/admin/usuarios')
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || (isEditing ? 'Error al actualizar' : 'Error al crear'))
    }
  }

  if (isEditing && loadingUsuario) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/admin/usuarios')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {isEditing ? 'Editar usuario' : 'Nuevo usuario'}
          </h1>
          <p className="text-sm text-muted-foreground">
            {isEditing ? 'Modificá los datos del usuario' : 'Creá un nuevo usuario en el tenant'}
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEditing ? 'Editar' : 'Crear'} usuario</CardTitle>
          <CardDescription>Completá todos los campos requeridos</CardDescription>
        </CardHeader>
        <CardContent>
          <Form {...form}>
            <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="nombre"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Nombre</FormLabel>
                      <FormControl>
                        <Input placeholder="Nombre" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={form.control}
                  name="apellidos"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Apellido</FormLabel>
                      <FormControl>
                        <Input placeholder="Apellido" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Email</FormLabel>
                    <FormControl>
                      <Input type="email" placeholder="usuario@ejemplo.com" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="password"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>{isEditing ? 'Nueva contraseña (dejar vacío para mantener)' : 'Contraseña'}</FormLabel>
                    <FormControl>
                      <Input type="password" placeholder={isEditing ? 'Dejar vacío para mantener' : 'Mínimo 8 caracteres'} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="legajo"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Legajo (opcional)</FormLabel>
                      <FormControl>
                        <Input placeholder="Nro de legajo" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={form.control}
                  name="regional"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Regional (opcional)</FormLabel>
                      <FormControl>
                        <Input placeholder="Regional" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-3 gap-4">
                <FormField
                  control={form.control}
                  name="dni"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>DNI (opcional)</FormLabel>
                      <FormControl>
                        <Input placeholder="Nro de DNI" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={form.control}
                  name="cuil"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>CUIL (opcional)</FormLabel>
                      <FormControl>
                        <Input placeholder="XX-XXXXXXXX-X" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={form.control}
                  name="cbu"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>CBU (opcional)</FormLabel>
                      <FormControl>
                        <Input placeholder="Nro de CBU" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="flex gap-4">
                <Button type="submit" disabled={crearMutation.isPending || actualizarMutation.isPending}>
                  {isEditing ? 'Actualizar' : 'Crear'} usuario
                </Button>
                <Button variant="outline" type="button" onClick={() => navigate('/admin/usuarios')}>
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
