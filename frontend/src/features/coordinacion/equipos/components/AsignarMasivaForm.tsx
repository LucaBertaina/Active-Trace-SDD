import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useState } from 'react'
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

const masivaSchema = z.object({
  materia_id: z.string().min(1, 'Seleccioná una materia'),
  carrera: z.string().min(1, 'La carrera es requerida'),
  cohorte: z.string().min(1, 'La cohorte es requerida'),
  rol: z.enum(['PROFESOR', 'TUTOR', 'NEXO', 'COORDINADOR']),
  vigencia_desde: z.string().min(1, 'Fecha desde requerida'),
  vigencia_hasta: z.string().min(1, 'Fecha hasta requerida'),
})

export type AsignarMasivaFormValues = z.infer<typeof masivaSchema>

interface AsignarMasivaFormProps {
  docentes: { id: string; nombre: string; apellido: string }[]
  materias: { id: string; nombre: string }[]
  carreras: string[]
  cohortes: string[]
  onSubmit: (data: AsignarMasivaFormValues & { docente_ids: string[] }) => void
  isSubmitting?: boolean
  error?: string | null
}

export function AsignarMasivaForm({
  docentes,
  materias,
  carreras,
  cohortes,
  onSubmit,
  isSubmitting,
  error,
}: AsignarMasivaFormProps) {
  const [selectedDocentes, setSelectedDocentes] = useState<string[]>([])

  const form = useForm<AsignarMasivaFormValues>({
    resolver: zodResolver(masivaSchema),
    defaultValues: {
      materia_id: '',
      carrera: '',
      cohorte: '',
      rol: 'PROFESOR',
      vigencia_desde: '',
      vigencia_hasta: '',
    },
  })

  const handleSubmit = (values: AsignarMasivaFormValues) => {
    if (selectedDocentes.length === 0) return
    onSubmit({ ...values, docente_ids: selectedDocentes })
  }

  const toggleDocente = (id: string) => {
    setSelectedDocentes((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id],
    )
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <div className="space-y-2">
          <FormLabel>Docentes a asignar</FormLabel>
          <div className="max-h-48 overflow-y-auto rounded-md border p-2">
            {docentes.length === 0 ? (
              <p className="p-2 text-sm text-muted-foreground">
                No hay docentes disponibles
              </p>
            ) : (
              docentes.map((d) => (
                <label
                  key={d.id}
                  className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 text-sm hover:bg-muted"
                >
                  <Checkbox
                    checked={selectedDocentes.includes(d.id)}
                    onCheckedChange={() => toggleDocente(d.id)}
                  />
                  <span>
                    {d.apellido}, {d.nombre}
                  </span>
                </label>
              ))
            )}
          </div>
          {selectedDocentes.length === 0 && (
            <p className="text-xs text-muted-foreground">
              Seleccioná al menos un docente
            </p>
          )}
        </div>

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

        <div className="grid grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="carrera"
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
            name="cohorte"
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

        <FormField
          control={form.control}
          name="rol"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Rol</FormLabel>
              <Select onValueChange={field.onChange} defaultValue={field.value}>
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar rol" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
                  <SelectItem value="PROFESOR">Profesor</SelectItem>
                  <SelectItem value="TUTOR">Tutor</SelectItem>
                  <SelectItem value="NEXO">Nexo</SelectItem>
                  <SelectItem value="COORDINADOR">Coordinador</SelectItem>
                </SelectContent>
              </Select>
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

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button type="submit" disabled={isSubmitting || selectedDocentes.length === 0}>
          {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Asignar {selectedDocentes.length > 0 ? `(${selectedDocentes.length} docentes)` : ''}
        </Button>
      </form>
    </Form>
  )
}
