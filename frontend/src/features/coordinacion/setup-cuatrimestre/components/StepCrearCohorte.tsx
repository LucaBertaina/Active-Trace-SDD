import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'

interface StepCrearCohorteProps {
  cohorte: SetupState['cohorte']
  onUpdate: (data: Partial<SetupState['cohorte']>) => void
}

export function StepCrearCohorte({ cohorte, onUpdate }: StepCrearCohorteProps) {
  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        Definí los datos básicos del nuevo cuatrimestre.
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="identificador">Identificador</Label>
          <Input
            id="identificador"
            placeholder="ej: 2026-1C"
            value={cohorte.identificador}
            onChange={(e) => onUpdate({ identificador: e.target.value })}
          />
          <p className="text-xs text-muted-foreground">Ej: 2026-1C, 2026-2C</p>
        </div>
        <div className="space-y-2">
          <Label htmlFor="nombre">Nombre</Label>
          <Input
            id="nombre"
            placeholder="ej: Primer Cuatrimestre 2026"
            value={cohorte.nombre}
            onChange={(e) => onUpdate({ nombre: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="vigencia_desde">Vigencia desde</Label>
          <Input
            id="vigencia_desde"
            type="date"
            value={cohorte.vigencia_desde}
            onChange={(e) => onUpdate({ vigencia_desde: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="vigencia_hasta">Vigencia hasta</Label>
          <Input
            id="vigencia_hasta"
            type="date"
            value={cohorte.vigencia_hasta}
            onChange={(e) => onUpdate({ vigencia_hasta: e.target.value })}
          />
        </div>
      </div>
    </div>
  )
}
