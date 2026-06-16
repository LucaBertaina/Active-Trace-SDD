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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Loader2 } from 'lucide-react'
import type { Convocatoria } from '@/features/coordinacion/coloquios/types'

const DIAS_SEMANA = [
  { value: 'LUNES', label: 'Lunes' },
  { value: 'MARTES', label: 'Martes' },
  { value: 'MIERCOLES', label: 'Miércoles' },
  { value: 'JUEVES', label: 'Jueves' },
  { value: 'VIERNES', label: 'Viernes' },
  { value: 'SABADO', label: 'Sábado' },
]

const convocatoriaSchema = z.object({
  materia_id: z.string().min(1, 'Seleccioná una materia'),
  nombre_instancia: z.string().min(3, 'El nombre debe tener al menos 3 caracteres'),
  dias_disponibles: z.array(z.string()).min(1, 'Seleccioná al menos un día'),
  cupos_por_dia: z.coerce.number().min(1, 'Debe haber al menos 1 cupo'),
})

export type ConvocatoriaFormValues = z.infer<typeof convocatoriaSchema>

interface ConvocatoriaFormProps {
  convocatoria?: Convocatoria
  materias: { id: string; nombre: string }[]
  onSubmit: (data: ConvocatoriaFormValues) => void
  isSubmitting?: boolean
  error?: string | null
}

export function ConvocatoriaForm({
  convocatoria,
  materias,
  onSubmit,
  isSubmitting,
  error,
}: ConvocatoriaFormProps) {
  const form = useForm<ConvocatoriaFormValues>({
    resolver: zodResolver(convocatoriaSchema),
    defaultValues: {
      materia_id: convocatoria?.materia_id ?? '',
      nombre_instancia: convocatoria?.nombre_instancia ?? '',
      dias_disponibles: convocatoria?.dias_disponibles ?? [],
      cupos_por_dia: convocatoria?.cupos_por_dia ?? 1,
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="materia_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Materia</FormLabel>
              <Select onValueChange={field.onChange} defaultValue={field.value}>
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar materia" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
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

        <FormField
          control={form.control}
          name="nombre_instancia"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nombre de la instancia</FormLabel>
              <FormControl>
                <Input placeholder="Ej: Primer llamado" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="dias_disponibles"
          render={() => (
            <FormItem>
              <FormLabel>Días disponibles</FormLabel>
              <div className="grid grid-cols-3 gap-2 rounded-md border p-3">
                {DIAS_SEMANA.map((dia) => (
                  <FormField
                    key={dia.value}
                    control={form.control}
                    name="dias_disponibles"
                    render={({ field }) => (
                      <FormItem className="flex items-center gap-2 space-y-0">
                        <FormControl>
                          <Checkbox
                            checked={field.value?.includes(dia.value)}
                            onCheckedChange={(checked) => {
                              const updated = checked
                                ? [...(field.value ?? []), dia.value]
                                : (field.value ?? []).filter((d) => d !== dia.value)
                              field.onChange(updated)
                            }}
                          />
                        </FormControl>
                        <FormLabel className="text-sm font-normal">
                          {dia.label}
                        </FormLabel>
                      </FormItem>
                    )}
                  />
                ))}
              </div>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="cupos_por_dia"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Cupos por día</FormLabel>
              <FormControl>
                <Input type="number" min={1} {...field} />
              </FormControl>
              {field.value <= 0 && (
                <p className="text-sm text-destructive">
                  Los cupos deben ser un número positivo
                </p>
              )}
              <FormMessage />
            </FormItem>
          )}
        />

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          {convocatoria ? 'Actualizar convocatoria' : 'Crear convocatoria'}
        </Button>
      </form>
    </Form>
  )
}
