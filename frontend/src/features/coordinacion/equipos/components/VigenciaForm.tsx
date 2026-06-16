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
import { Loader2 } from 'lucide-react'

const vigenciaSchema = z.object({
  vigencia_desde: z.string().min(1, 'Fecha desde requerida'),
  vigencia_hasta: z.string().min(1, 'Fecha hasta requerida'),
})

export type VigenciaFormValues = z.infer<typeof vigenciaSchema>

interface VigenciaFormProps {
  defaultDesde?: string
  defaultHasta?: string
  onSubmit: (data: VigenciaFormValues) => void
  isSubmitting?: boolean
  error?: string | null
}

export function VigenciaForm({
  defaultDesde,
  defaultHasta,
  onSubmit,
  isSubmitting,
  error,
}: VigenciaFormProps) {
  const form = useForm<VigenciaFormValues>({
    resolver: zodResolver(vigenciaSchema),
    defaultValues: {
      vigencia_desde: defaultDesde ?? '',
      vigencia_hasta: defaultHasta ?? '',
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="vigencia_desde"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Desde</FormLabel>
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
                <FormLabel>Hasta</FormLabel>
                <FormControl>
                  <Input type="date" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Actualizar vigencia
        </Button>
      </form>
    </Form>
  )
}
