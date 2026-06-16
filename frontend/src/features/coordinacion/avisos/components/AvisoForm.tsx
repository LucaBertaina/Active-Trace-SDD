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
import { Switch } from '@/shared/components/ui/switch'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Loader2 } from 'lucide-react'
import { useState } from 'react'
import type { Aviso, AlcanceAviso } from '@/features/coordinacion/avisos/types'

const avisoSchema = z.object({
  titulo: z.string().min(3, 'El título debe tener al menos 3 caracteres'),
  cuerpo: z.string().min(10, 'El cuerpo debe tener al menos 10 caracteres'),
  alcance: z.enum(['global', 'materia', 'cohorte']),
  materia_id: z.string().optional(),
  cohorte_id: z.string().optional(),
  severidad: z.enum(['info', 'warning', 'critical']),
  roles_destinatarios: z.array(z.string()).min(1, 'Seleccioná al menos un rol'),
  vigencia_desde: z.string().min(1, 'Fecha desde requerida'),
  vigencia_hasta: z.string().min(1, 'Fecha hasta requerida'),
  orden: z.coerce.number().min(0, 'Debe ser un número positivo'),
  require_ack: z.boolean(),
  activo: z.boolean(),
})

export type AvisoFormValues = z.infer<typeof avisoSchema>

const ROLES_OPTIONS = [
  { value: 'PROFESOR', label: 'Profesor' },
  { value: 'TUTOR', label: 'Tutor' },
  { value: 'NEXO', label: 'Nexo' },
  { value: 'COORDINADOR', label: 'Coordinador' },
  { value: 'ALUMNO', label: 'Alumno' },
]

interface AvisoFormProps {
  aviso?: Aviso
  materias?: { id: string; nombre: string }[]
  cohortes?: { id: string; nombre: string }[]
  onSubmit: (data: AvisoFormValues) => void
  isSubmitting?: boolean
  error?: string | null
}

export function AvisoForm({
  aviso,
  materias = [],
  cohortes = [],
  onSubmit,
  isSubmitting,
  error,
}: AvisoFormProps) {
  const [alcance, setAlcance] = useState<AlcanceAviso>(aviso?.alcance ?? 'global')

  const form = useForm<AvisoFormValues>({
    resolver: zodResolver(avisoSchema),
    defaultValues: {
      titulo: aviso?.titulo ?? '',
      cuerpo: aviso?.cuerpo ?? '',
      alcance: aviso?.alcance ?? 'global',
      materia_id: aviso?.materia_id ?? '',
      cohorte_id: aviso?.cohorte_id ?? '',
      severidad: aviso?.severidad ?? 'info',
      roles_destinatarios: aviso?.roles_destinatarios ?? [],
      vigencia_desde: aviso?.vigencia_desde ?? '',
      vigencia_hasta: aviso?.vigencia_hasta ?? '',
      orden: aviso?.orden ?? 0,
      require_ack: aviso?.require_ack ?? false,
      activo: aviso?.activo ?? true,
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
        <FormField
          control={form.control}
          name="titulo"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Título</FormLabel>
              <FormControl>
                <Input placeholder="Título del aviso" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="cuerpo"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Cuerpo</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Contenido del aviso..."
                  className="min-h-[120px]"
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <div className="grid grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="alcance"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Alcance</FormLabel>
                <Select
                  onValueChange={(value) => {
                    field.onChange(value)
                    setAlcance(value as AlcanceAviso)
                  }}
                  defaultValue={field.value}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar alcance" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="global">Global</SelectItem>
                    <SelectItem value="materia">Por materia</SelectItem>
                    <SelectItem value="cohorte">Por cohorte</SelectItem>
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="severidad"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Severidad</FormLabel>
                <Select onValueChange={field.onChange} defaultValue={field.value}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar severidad" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="info">Info</SelectItem>
                    <SelectItem value="warning">Advertencia</SelectItem>
                    <SelectItem value="critical">Crítica</SelectItem>
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {alcance === 'materia' && (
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
        )}

        {alcance === 'cohorte' && (
          <FormField
            control={form.control}
            name="cohorte_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Cohorte</FormLabel>
                <Select onValueChange={field.onChange} defaultValue={field.value}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar cohorte" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {cohortes.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.nombre}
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
          name="roles_destinatarios"
          render={() => (
            <FormItem>
              <FormLabel>Roles destinatarios</FormLabel>
              <div className="grid grid-cols-2 gap-2 rounded-md border p-3">
                {ROLES_OPTIONS.map((rol) => (
                  <FormField
                    key={rol.value}
                    control={form.control}
                    name="roles_destinatarios"
                    render={({ field }) => (
                      <FormItem className="flex items-center gap-2 space-y-0">
                        <FormControl>
                          <Checkbox
                            checked={field.value?.includes(rol.value)}
                            onCheckedChange={(checked) => {
                              const updated = checked
                                ? [...(field.value ?? []), rol.value]
                                : (field.value ?? []).filter((v) => v !== rol.value)
                              field.onChange(updated)
                            }}
                          />
                        </FormControl>
                        <FormLabel className="text-sm font-normal">
                          {rol.label}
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

        <div className="grid grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="vigencia_desde"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Vigencia desde</FormLabel>
                <FormControl>
                  <Input type="date" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="vigencia_hasta"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Vigencia hasta</FormLabel>
                <FormControl>
                  <Input type="date" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="orden"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Orden</FormLabel>
                <FormControl>
                  <Input type="number" min={0} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <div className="flex items-end gap-4">
            <FormField
              control={form.control}
              name="require_ack"
              render={({ field }) => (
                <FormItem className="flex items-center gap-2 space-y-0">
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <FormLabel className="text-sm">Requiere acuse de recibo</FormLabel>
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name="activo"
              render={({ field }) => (
                <FormItem className="flex items-center gap-2 space-y-0">
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <FormLabel className="text-sm">Activo</FormLabel>
                </FormItem>
              )}
            />
          </div>
        </div>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          {aviso ? 'Actualizar aviso' : 'Publicar aviso'}
        </Button>
      </form>
    </Form>
  )
}
