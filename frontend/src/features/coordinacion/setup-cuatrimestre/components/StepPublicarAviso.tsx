import { Input } from '@/shared/components/ui/input'
import { Textarea } from '@/shared/components/ui/textarea'
import { Label } from '@/shared/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'

import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'

interface StepPublicarAvisoProps {
  aviso: SetupState['aviso']
  cohorteNombre: string
  onUpdate: (data: Partial<SetupState['aviso']>) => void
}

const ROLES = [
  { value: 'ALUMNO', label: 'Alumnos' },
  { value: 'PROFESOR', label: 'Profesores' },
  { value: 'TUTOR', label: 'Tutores' },
  { value: 'NEXO', label: 'Nexos' },
  { value: 'COORDINADOR', label: 'Coordinadores' },
  { value: 'ADMIN', label: 'Administradores' },
]

const SEVERIDADES = [
  { value: 'info', label: 'Información' },
  { value: 'warning', label: 'Advertencia' },
  { value: 'urgent', label: 'Urgente' },
]

export function StepPublicarAviso({ aviso, cohorteNombre, onUpdate }: StepPublicarAvisoProps) {
  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
        Publicá un aviso de bienvenida para los participantes de{' '}
        <strong>{cohorteNombre || 'la nueva cohorte'}</strong>.
      </p>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="a_titulo">Título</Label>
          <Input
            id="a_titulo"
            value={aviso.titulo}
            onChange={(e) => onUpdate({ titulo: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="a_severidad">Severidad</Label>
          <Select
            value={aviso.severidad}
            onValueChange={(v) => onUpdate({ severidad: v })}
          >
            <SelectTrigger id="a_severidad">
              <SelectValue placeholder="Severidad" />
            </SelectTrigger>
            <SelectContent>
              {SEVERIDADES.map((s) => (
                <SelectItem key={s.value} value={s.value}>
                  {s.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="a_cuerpo">Mensaje</Label>
        <Textarea
          id="a_cuerpo"
          rows={4}
          value={aviso.cuerpo}
          onChange={(e) => onUpdate({ cuerpo: e.target.value })}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="a_alcance">Alcance</Label>
        <Select
          value={aviso.alcance}
          onValueChange={(v) => onUpdate({ alcance: v })}
        >
          <SelectTrigger id="a_alcance">
            <SelectValue placeholder="Alcance" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="cohorte">Solo esta cohorte</SelectItem>
            <SelectItem value="carrera">Toda la carrera</SelectItem>
            <SelectItem value="institucion">Toda la institución</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-2">
        <Label>Roles destinatarios</Label>
        <div className="flex flex-wrap gap-2">
          {ROLES.map((r) => (
            <button
              key={r.value}
              type="button"
              onClick={() => {
                const exists = aviso.roles_destinatarios.includes(r.value)
                const updated = exists
                  ? aviso.roles_destinatarios.filter((v) => v !== r.value)
                  : [...aviso.roles_destinatarios, r.value]
                onUpdate({ roles_destinatarios: updated })
              }}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                aviso.roles_destinatarios.includes(r.value)
                  ? 'border-primary bg-primary text-primary-foreground'
                  : 'border-input bg-background hover:bg-muted'
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="a_vdesde">Vigencia desde</Label>
          <Input
            id="a_vdesde"
            type="date"
            value={aviso.vigencia_desde}
            onChange={(e) => onUpdate({ vigencia_desde: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="a_vhasta">Vigencia hasta</Label>
          <Input
            id="a_vhasta"
            type="date"
            value={aviso.vigencia_hasta}
            onChange={(e) => onUpdate({ vigencia_hasta: e.target.value })}
          />
        </div>
      </div>
    </div>
  )
}
