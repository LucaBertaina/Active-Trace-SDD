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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { Loader2 } from 'lucide-react'

const clonarSchema = z.object({
  origen_materia_id: z.string().min(1, 'Seleccioná materia origen'),
  origen_carrera: z.string().min(1, 'Seleccioná carrera origen'),
  origen_cohorte: z.string().min(1, 'Seleccioná cohorte origen'),
  destino_materia_id: z.string().min(1, 'Seleccioná materia destino'),
  destino_carrera: z.string().min(1, 'Seleccioná carrera destino'),
  destino_cohorte: z.string().min(1, 'Seleccioná cohorte destino'),
})

export type ClonarFormValues = z.infer<typeof clonarSchema>

interface ClonarFormProps {
  materias: { id: string; nombre: string }[]
  carreras: string[]
  cohortes: string[]
  onSubmit: (data: ClonarFormValues) => void
  isSubmitting?: boolean
  error?: string | null
  warning?: string | null
  onConfirmWarning?: () => void
}

export function ClonarForm({
  materias,
  carreras,
  cohortes,
  onSubmit,
  isSubmitting,
  error,
  warning,
  onConfirmWarning,
}: ClonarFormProps) {
  const form = useForm<ClonarFormValues>({
    resolver: zodResolver(clonarSchema),
    defaultValues: {
      origen_materia_id: '',
      origen_carrera: '',
      origen_cohorte: '',
      destino_materia_id: '',
      destino_carrera: '',
      destino_cohorte: '',
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
        <div>
          <h3 className="mb-3 text-sm font-medium text-muted-foreground">Equipo Origen</h3>
          <div className="space-y-4">
            <FormField
              control={form.control}
              name="origen_materia_id"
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
            <div className="grid grid-cols-2 gap-4">
              <FormField
                control={form.control}
                name="origen_carrera"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Carrera</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {carreras.map((c) => (
                          <SelectItem key={c} value={c}>
                            {c}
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
                name="origen_cohorte"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Cohorte</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {cohortes.map((c) => (
                          <SelectItem key={c} value={c}>
                            {c}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </div>
        </div>

        <div>
          <h3 className="mb-3 text-sm font-medium text-muted-foreground">Equipo Destino</h3>
          <div className="space-y-4">
            <FormField
              control={form.control}
              name="destino_materia_id"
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
            <div className="grid grid-cols-2 gap-4">
              <FormField
                control={form.control}
                name="destino_carrera"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Carrera</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {carreras.map((c) => (
                          <SelectItem key={c} value={c}>
                            {c}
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
                name="destino_cohorte"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Cohorte</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {cohortes.map((c) => (
                          <SelectItem key={c} value={c}>
                            {c}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </div>
        </div>

        {warning && (
          <div className="rounded-md border border-yellow-200 bg-yellow-50 p-3 text-sm text-yellow-800 dark:border-yellow-900 dark:bg-yellow-950 dark:text-yellow-200">
            <p className="mb-2">{warning}</p>
            {onConfirmWarning && (
              <Button type="button" variant="outline" size="sm" onClick={onConfirmWarning}>
                Confirmar y sobrescribir
              </Button>
            )}
          </div>
        )}

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Clonar equipo
        </Button>
      </form>
    </Form>
  )
}
