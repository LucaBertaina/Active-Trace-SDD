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
import type { SalarioPlus, SalarioPlusFormData } from '@/features/finanzas/types'

const salarioPlusSchema = z.object({
  grupo: z.string().min(1, 'Requerido').max(100),
  rol: z.string().min(1, 'Requerido').max(100),
  monto: z.coerce.number().positive('El monto debe ser mayor a 0'),
  vigencia_desde: z.string().min(1, 'Requerido'),
  vigencia_hasta: z.string().optional(),
})

interface SalarioPlusFormProps {
  salario?: SalarioPlus
  onSubmit: (data: SalarioPlusFormData) => Promise<void>
  isSubmitting: boolean
}

export function SalarioPlusForm({ salario, onSubmit, isSubmitting }: SalarioPlusFormProps) {
  const form = useForm<SalarioPlusFormData>({
    resolver: zodResolver(salarioPlusSchema),
    defaultValues: {
      grupo: salario?.grupo ?? '',
      rol: salario?.rol ?? '',
      monto: salario?.monto ?? 0,
      vigencia_desde: salario?.vigencia_desde ?? '',
      vigencia_hasta: salario?.vigencia_hasta ?? '',
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="grupo"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Grupo</FormLabel>
              <FormControl>
                <Input placeholder="Ej: Antigüedad" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="rol"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Rol</FormLabel>
              <FormControl>
                <Input placeholder="Ej: Profesor Adjunto" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="monto"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Monto</FormLabel>
              <FormControl>
                <Input type="number" step="0.01" min="0" placeholder="0.00" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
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
              <FormLabel>Vigencia hasta (opcional)</FormLabel>
              <FormControl>
                <Input type="date" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Guardando...' : salario ? 'Actualizar' : 'Crear'}
        </Button>
      </form>
    </Form>
  )
}
