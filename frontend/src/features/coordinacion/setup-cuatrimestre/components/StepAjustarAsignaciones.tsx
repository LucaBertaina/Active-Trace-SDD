import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/components/ui/table'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { Trash2, Plus } from 'lucide-react'
import { useState } from 'react'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'

interface StepAjustarAsignacionesProps {
  asignaciones: SetupState['asignaciones']
  onAdd: (asignacion: SetupState['asignaciones'][0]) => void
  onRemove: (index: number) => void
}

const ROLES = [
  { value: 'PROFESOR', label: 'Profesor' },
  { value: 'TUTOR', label: 'Tutor' },
  { value: 'JTP', label: 'JTP' },
  { value: 'AYUDANTE', label: 'Ayudante' },
]

export function StepAjustarAsignaciones({ asignaciones, onAdd, onRemove }: StepAjustarAsignacionesProps) {
  const [nueva, setNueva] = useState({
    docente_id: '',
    materia_id: '',
    rol: 'PROFESOR',
    vigencia_desde: '',
    vigencia_hasta: '',
  })

  const handleAdd = () => {
    if (!nueva.docente_id || !nueva.materia_id) return
    onAdd(nueva)
    setNueva({
      docente_id: '',
      materia_id: '',
      rol: 'PROFESOR',
      vigencia_desde: '',
      vigencia_hasta: '',
    })
  }

  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        Ajustá las asignaciones docentes para el nuevo cuatrimestre.
      </p>

      <div className="rounded-lg border bg-muted/30 p-4">
        <h4 className="mb-3 text-sm font-medium">Nueva asignación</h4>
        <div className="grid gap-3 sm:grid-cols-5">
          <div className="space-y-1">
            <Label htmlFor="docente_id">Docente ID</Label>
            <Input
              id="docente_id"
              placeholder="ID del docente"
              value={nueva.docente_id}
              onChange={(e) => setNueva({ ...nueva, docente_id: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="materia_id">Materia ID</Label>
            <Input
              id="materia_id"
              placeholder="ID de materia"
              value={nueva.materia_id}
              onChange={(e) => setNueva({ ...nueva, materia_id: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="rol">Rol</Label>
            <Select value={nueva.rol} onValueChange={(v) => setNueva({ ...nueva, rol: v })}>
              <SelectTrigger id="rol">
                <SelectValue placeholder="Rol" />
              </SelectTrigger>
              <SelectContent>
                {ROLES.map((r) => (
                  <SelectItem key={r.value} value={r.value}>
                    {r.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="vig_desde">Vigencia desde</Label>
            <Input
              id="vig_desde"
              type="date"
              value={nueva.vigencia_desde}
              onChange={(e) => setNueva({ ...nueva, vigencia_desde: e.target.value })}
            />
          </div>
          <div className="flex items-end">
            <Button onClick={handleAdd} size="sm" className="w-full">
              <Plus className="mr-1 h-4 w-4" />
              Agregar
            </Button>
          </div>
        </div>
      </div>

      {asignaciones.length > 0 ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Docente</TableHead>
              <TableHead>Materia</TableHead>
              <TableHead>Rol</TableHead>
              <TableHead>Vigencia</TableHead>
              <TableHead className="w-12" />
            </TableRow>
          </TableHeader>
          <TableBody>
            {asignaciones.map((a, i) => (
              <TableRow key={i}>
                <TableCell className="font-mono text-xs">{a.docente_id}</TableCell>
                <TableCell className="font-mono text-xs">{a.materia_id}</TableCell>
                <TableCell>{a.rol}</TableCell>
                <TableCell className="text-xs">
                  {a.vigencia_desde} — {a.vigencia_hasta}
                </TableCell>
                <TableCell>
                  <Button variant="ghost" size="icon" onClick={() => onRemove(i)}>
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : (
        <p className="text-sm text-muted-foreground">
          Sin asignaciones todavía. Agregá docentes al equipo.
        </p>
      )}
    </div>
  )
}
