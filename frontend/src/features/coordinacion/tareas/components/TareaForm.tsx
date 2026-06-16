import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { Loader2 } from 'lucide-react'

const tareaSchema = z.object({
  titulo: z.string().min(3, 'El título debe tener al menos 3 caracteres'),
  descripcion: z.string().min(10, 'La descripción debe tener al menos 10 caracteres'),
  docente_asignado_id: z.string().min(1, 'Seleccioná un docente'),
  materia_id: z.string().optional(),
  criterio_cierre: z.string().optional(),
})

export type TareaFormValues = z.infer<typeof tareaSchema>

interface TareaFormProps {
  docentes: { id: string; nombre: string; apellido: string }[]
  materias?: { id: string; nombre: string }[]
  onSubmit: (data: TareaFormValues) => void
  isSubmitting?: boolean
  error?: string | null
}

export function TareaForm({
  docentes,
  materias = [],
  onSubmit,
  isSubmitting,
  error,
}: TareaFormProps) {
  const form = useForm<TareaFormValues>({
    resolver: zodResolver(tareaSchema),
    defaultValues: {
      titulo: '',
      descripcion: '',
      docente_asignado_id: '',
      materia_id: '',
      criterio_cierre: '',
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="titulo"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Título</FormLabel>
              <FormControl>
                <Input placeholder="Título de la tarea" {...field} />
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
              <FormLabel>Descripción</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Descripción detallada de la tarea..."
                  className="min-h-[100px]"
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="docente_asignado_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Docente asignado</FormLabel>
              <Select onValueChange={field.onChange} defaultValue={field.value}>
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar docente" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
                  {docentes.map((d) => (
                    <SelectItem key={d.id} value={d.id}>
                      {d.apellido}, {d.nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />

        {materias.length > 0 && (
          <FormField
            control={form.control}
            name="materia_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Materia (opcional)</FormLabel>
                <Select onValueChange={field.onChange} defaultValue={field.value}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Sin materia específica" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="">Sin materia</SelectItem>
                    {materias.map((m) => (
                      <SelectItem key={m.id} value={m.id}>
                        {m.nombre}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        )}

        <FormField
          control={form.control}
          name="criterio_cierre"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Criterio de cierre (opcional)</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="¿Qué condiciones debe cumplir la tarea para darse por cerrada?"
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Crear tarea
        </Button>
      </form>
    </Form>
  )
}
