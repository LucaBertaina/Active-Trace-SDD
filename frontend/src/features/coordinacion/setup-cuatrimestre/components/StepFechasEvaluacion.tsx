import { useState } from 'react'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { Button } from '@/shared/components/ui/button'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/components/ui/table'
import { Trash2, Plus } from 'lucide-react'

interface StepFechasEvaluacionProps {
  fechas: SetupState['fechasEvaluacion']
  onAdd: (fecha: SetupState['fechasEvaluacion'][0]) => void
}

interface NuevaFecha {
  materia_id: string
  tipo: 'parcial' | 'tp' | 'coloquio'
  fecha: string
  descripcion: string
}

const TIPOS = [
  { value: 'parcial', label: 'Parcial' },
  { value: 'tp', label: 'Trabajo Práctico' },
  { value: 'coloquio', label: 'Coloquio' },
]

export function StepFechasEvaluacion({ fechas, onAdd }: StepFechasEvaluacionProps) {
  const [nueva, setNueva] = useState<NuevaFecha>({
    materia_id: '',
    tipo: 'parcial',
    fecha: '',
    descripcion: '',
  })

  const handleAdd = () => {
    if (!nueva.materia_id || !nueva.fecha) return
    onAdd(nueva)
    setNueva({ materia_id: '', tipo: 'parcial', fecha: '', descripcion: '' })
  }

  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        Registrá las fechas clave de evaluación del cuatrimestre.
      </p>

      <div className="rounded-lg border bg-muted/30 p-4">
        <h4 className="mb-3 text-sm font-medium">Nueva fecha</h4>
        <div className="grid gap-3 sm:grid-cols-4">
          <div className="space-y-1">
            <Label htmlFor="f_mat">Materia ID</Label>
            <Input
              id="f_mat"
              placeholder="ID de materia"
              value={nueva.materia_id}
              onChange={(e) => setNueva({ ...nueva, materia_id: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="f_tipo">Tipo</Label>
            <Select value={nueva.tipo} onValueChange={(v: string) => setNueva({ ...nueva, tipo: v as SetupState['fechasEvaluacion'][0]['tipo'] })}>
              <SelectTrigger id="f_tipo">
                <SelectValue placeholder="Tipo" />
              </SelectTrigger>
              <SelectContent>
                {TIPOS.map((t) => (
                  <SelectItem key={t.value} value={t.value}>
                    {t.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="f_fecha">Fecha</Label>
            <Input
              id="f_fecha"
              type="date"
              value={nueva.fecha}
              onChange={(e) => setNueva({ ...nueva, fecha: e.target.value })}
            />
          </div>
          <div className="flex items-end">
            <Button onClick={handleAdd} size="sm" className="w-full">
              <Plus className="mr-1 h-4 w-4" />
              Agregar
            </Button>
          </div>
        </div>
        <div className="mt-3 space-y-1">
          <Label htmlFor="f_desc">Descripción</Label>
          <Input
            id="f_desc"
            placeholder="ej: Primer parcial"
            value={nueva.descripcion}
            onChange={(e) => setNueva({ ...nueva, descripcion: e.target.value })}
          />
        </div>
      </div>

      {fechas.length > 0 ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Materia</TableHead>
              <TableHead>Tipo</TableHead>
              <TableHead>Fecha</TableHead>
              <TableHead>Descripción</TableHead>
              <TableHead className="w-12" />
            </TableRow>
          </TableHeader>
          <TableBody>
            {fechas.map((f, i) => (
              <TableRow key={i}>
                <TableCell className="font-mono text-xs">{f.materia_id}</TableCell>
                <TableCell>{TIPOS.find((t) => t.value === f.tipo)?.label ?? f.tipo}</TableCell>
                <TableCell>{f.fecha}</TableCell>
                <TableCell className="text-muted-foreground">{f.descripcion}</TableCell>
                <TableCell>
                  <Button variant="ghost" size="icon" disabled>
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : (
        <p className="text-sm text-muted-foreground">
          Sin fechas registradas todavía.
        </p>
      )}
    </div>
  )
}
