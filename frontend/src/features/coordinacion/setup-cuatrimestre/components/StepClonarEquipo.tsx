import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'

interface StepClonarEquipoProps {
  clonar: SetupState['clonar']
  onUpdate: (data: Partial<SetupState['clonar']>) => void
}

export function StepClonarEquipo({ clonar, onUpdate }: StepClonarEquipoProps) {
  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        Cloná las asignaciones docentes desde un cuatrimestre anterior.
      </p>
      <div className="rounded-lg border bg-muted/30 p-4">
        <h4 className="mb-2 text-sm font-medium">Origen</h4>
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="space-y-2">
            <Label htmlFor="origen_materia_id">Materia</Label>
            <Input
              id="origen_materia_id"
              placeholder="ID materia origen"
              value={clonar.origen_materia_id}
              onChange={(e) => onUpdate({ origen_materia_id: e.target.value })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="origen_carrera">Carrera</Label>
            <Input
              id="origen_carrera"
              placeholder="Carrera origen"
              value={clonar.origen_carrera}
              onChange={(e) => onUpdate({ origen_carrera: e.target.value })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="origen_cohorte">Cohorte</Label>
            <Input
              id="origen_cohorte"
              placeholder="ej: 2025-2C"
              value={clonar.origen_cohorte}
              onChange={(e) => onUpdate({ origen_cohorte: e.target.value })}
            />
          </div>
        </div>
      </div>
      <div className="rounded-lg border bg-muted/30 p-4">
        <h4 className="mb-2 text-sm font-medium">Destino</h4>
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="space-y-2">
            <Label htmlFor="destino_materia_id">Materia</Label>
            <Input
              id="destino_materia_id"
              placeholder="ID materia destino"
              value={clonar.destino_materia_id}
              onChange={(e) => onUpdate({ destino_materia_id: e.target.value })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="destino_carrera">Carrera</Label>
            <Input
              id="destino_carrera"
              placeholder="Carrera destino"
              value={clonar.destino_carrera}
              onChange={(e) => onUpdate({ destino_carrera: e.target.value })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="destino_cohorte">Cohorte</Label>
            <Input
              id="destino_cohorte"
              placeholder="ej: 2026-1C"
              value={clonar.destino_cohorte}
              onChange={(e) => onUpdate({ destino_cohorte: e.target.value })}
            />
          </div>
        </div>
      </div>
    </div>
  )
}
