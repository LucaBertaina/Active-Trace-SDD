import { Input } from '@/shared/components/ui/input'
import { Button } from '@/shared/components/ui/button'
import { Search, X } from 'lucide-react'

interface AuditFilterBarProps {
  desde: string
  hasta: string
  materiaId: string
  actorId: string
  onDesdeChange: (value: string) => void
  onHastaChange: (value: string) => void
  onMateriaIdChange: (value: string) => void
  onActorIdChange: (value: string) => void
  onClear: () => void
}

export function AuditFilterBar({
  desde,
  hasta,
  materiaId,
  actorId,
  onDesdeChange,
  onHastaChange,
  onMateriaIdChange,
  onActorIdChange,
  onClear,
}: AuditFilterBarProps) {
  const hasFilters = desde || hasta || materiaId || actorId

  return (
    <div className="flex flex-wrap items-end gap-4">
      <div className="space-y-1">
        <label className="text-xs text-muted-foreground">Desde</label>
        <Input type="date" value={desde} onChange={(e) => onDesdeChange(e.target.value)} className="w-40" />
      </div>
      <div className="space-y-1">
        <label className="text-xs text-muted-foreground">Hasta</label>
        <Input type="date" value={hasta} onChange={(e) => onHastaChange(e.target.value)} className="w-40" />
      </div>
      <div className="space-y-1">
        <label className="text-xs text-muted-foreground">Materia ID</label>
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Buscar materia..."
            value={materiaId}
            onChange={(e) => onMateriaIdChange(e.target.value)}
            className="w-48 pl-8"
          />
        </div>
      </div>
      <div className="space-y-1">
        <label className="text-xs text-muted-foreground">Actor ID</label>
        <Input
          placeholder="ID del actor..."
          value={actorId}
          onChange={(e) => onActorIdChange(e.target.value)}
          className="w-48"
        />
      </div>
      {hasFilters && (
        <Button variant="ghost" size="sm" onClick={onClear}>
          <X className="mr-1 h-3 w-3" />
          Limpiar filtros
        </Button>
      )}
    </div>
  )
}
