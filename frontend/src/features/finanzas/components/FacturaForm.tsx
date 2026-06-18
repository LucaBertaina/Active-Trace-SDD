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
import type { FacturaFormData } from '@/features/finanzas/types'

const facturaSchema = z.object({
  usuario_id: z.string().min(1, 'Requerido'),
  periodo: z.string().min(1, 'Requerido').regex(/^\d{4}-\d{2}$/, 'Formato YYYY-MM'),
  monto: z.coerce.number().positive('El monto debe ser mayor a 0'),
  descripcion: z.string().max(500).optional(),
})

interface FacturaFormProps {
  onSubmit: (data: FacturaFormData) => Promise<void>
  isSubmitting: boolean
}

export function FacturaForm({ onSubmit, isSubmitting }: FacturaFormProps) {
  const form = useForm<FacturaFormData>({
    resolver: zodResolver(facturaSchema),
    defaultValues: {
      usuario_id: '',
      periodo: '',
      monto: 0,
      descripcion: '',
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="usuario_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Usuario ID</FormLabel>
              <FormControl>
                <Input placeholder="ID del usuario facturante" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="periodo"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Período</FormLabel>
              <FormControl>
                <Input placeholder="YYYY-MM" {...field} />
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
          name="descripcion"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Descripción (opcional)</FormLabel>
              <FormControl>
                <Textarea placeholder="Descripción de la factura" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Guardando...' : 'Crear factura'}
        </Button>
      </form>
    </Form>
  )
}
