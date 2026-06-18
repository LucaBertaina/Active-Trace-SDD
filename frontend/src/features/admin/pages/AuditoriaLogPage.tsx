import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { AuditoriaLogTable } from '@/features/admin/components/AuditoriaLogTable'
import { AuditFilterBar } from '@/features/admin/components/AuditFilterBar'
import { useUltimasAcciones } from '@/features/admin/hooks/useAuditoria'
import { ArrowLeft, ChevronLeft, ChevronRight } from 'lucide-react'
import type { AuditoriaFilters } from '@/features/admin/types'

export default function AuditoriaLogPage() {
  const navigate = useNavigate()
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')
  const [materiaId, setMateriaId] = useState('')
  const [actorId, setActorId] = useState('')
  const [limit, setLimit] = useState(50)
  const [page, setPage] = useState(1)

  const filters: AuditoriaFilters = {
    limit,
    ...(desde ? { desde } : {}),
    ...(hasta ? { hasta } : {}),
    ...(materiaId ? { materia_id: materiaId } : {}),
    ...(actorId ? { actor_id: actorId } : {}),
  }

  const { data, isLoading, error, refetch } = useUltimasAcciones(filters)

  const handleClearFilters = () => {
    setDesde('')
    setHasta('')
    setMateriaId('')
    setActorId('')
    setLimit(50)
    setPage(1)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/admin/auditoria')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Log de Auditoría</h1>
          <p className="text-sm text-muted-foreground">
            Registro completo de acciones del sistema
          </p>
        </div>
      </div>

      {/* Filters */}
      <AuditFilterBar
        desde={desde}
        hasta={hasta}
        materiaId={materiaId}
        actorId={actorId}
        onDesdeChange={setDesde}
        onHastaChange={setHasta}
        onMateriaIdChange={setMateriaId}
        onActorIdChange={setActorId}
        onClear={handleClearFilters}
      />

      {/* Limit selector */}
      <div className="flex items-center gap-2">
        <span className="text-sm text-muted-foreground">Resultados por página:</span>
        <Select value={String(limit)} onValueChange={(v) => { setLimit(Number(v)); setPage(1) }}>
          <SelectTrigger className="w-24">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="25">25</SelectItem>
            <SelectItem value="50">50</SelectItem>
            <SelectItem value="100">100</SelectItem>
            <SelectItem value="200">200</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <AuditoriaLogTable
        data={data}
        isLoading={isLoading}
        error={error ? 'Error al cargar el log de auditoría' : null}
        onRetry={refetch}
      />
    </div>
  )
}
