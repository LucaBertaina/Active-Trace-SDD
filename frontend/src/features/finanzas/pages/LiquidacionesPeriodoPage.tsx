import { useState, useCallback, useEffect, useMemo, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Input } from '@/shared/components/ui/input'
import { Button } from '@/shared/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { Spinner } from '@/shared/components/Spinner'
import { EmptyState } from '@/shared/components/EmptyState'
import { LiquidacionPreviewTable } from '@/features/finanzas/components/LiquidacionPreviewTable'
import { LiquidacionKPICards } from '@/features/finanzas/components/LiquidacionKPICards'
import { LiquidacionSegmentFilter, type Segmento } from '@/features/finanzas/components/LiquidacionSegmentFilter'
import { useLiquidacionPreview, useCerrarLiquidacion } from '@/features/finanzas/hooks/useLiquidaciones'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { toast } from 'sonner'
import { useCohortes } from '@/features/admin/hooks/useCohortes'

function useDefaultPeriodo(): string {
  return useMemo(() => {
    const now = new Date()
    const y = now.getFullYear()
    const m = now.getMonth() // 0-indexed
    if (m === 0) return `${y - 1}-12`
    return `${y}-${String(m).padStart(2, '0')}`
  }, [])
}

export default function LiquidacionesPeriodoPage() {
  const navigate = useNavigate()
  const defaultPeriodo = useDefaultPeriodo()
  const [cohorteId, setCohorteId] = useState('')
  const [periodo, setPeriodo] = useState(defaultPeriodo)
  const [segmento, setSegmento] = useState<Segmento>('general')
  const [liquidacionToClose, setLiquidacionToClose] = useState<string | null>(null)

  const { data: cohortes, isLoading: loadingCohortes } = useCohortes()

  // Auto-select si solo hay un cohorte (una sola vez al cargar)
  const hasAutoSelectedCohorte = useRef(false)
  useEffect(() => {
    if (cohortes && cohortes.length === 1 && !hasAutoSelectedCohorte.current) {
      setCohorteId(cohortes[0].id)
      hasAutoSelectedCohorte.current = true
    }
  }, [cohortes])
  const { data: previewData, isLoading, error, refetch } = useLiquidacionPreview(cohorteId, periodo)
  const cerrarMutation = useCerrarLiquidacion()

  const handleCerrar = useCallback(async () => {
    if (!liquidacionToClose) return
    try {
      await cerrarMutation.mutateAsync(liquidacionToClose)
      toast.success('Liquidación cerrada correctamente')
      setLiquidacionToClose(null)
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || 'Error al cerrar la liquidación')
    }
  }, [liquidacionToClose, cerrarMutation])

  const filteredItems = previewData?.items.filter((item) => {
    if (segmento === 'nexo') return item.es_nexo
    if (segmento === 'factura') return item.excluido_por_factura
    return true
  }) ?? []

  const segmentCounts = {
    general: previewData?.items.filter((i) => !i.es_nexo && !i.excluido_por_factura).length ?? 0,
    nexo: previewData?.items.filter((i) => i.es_nexo).length ?? 0,
    factura: previewData?.items.filter((i) => i.excluido_por_factura).length ?? 0,
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-heading text-2xl font-semibold tracking-tight">
            Liquidaciones del Período
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Calculá y gestioná las liquidaciones del período actual
          </p>
        </div>
        <Button variant="outline" onClick={() => navigate('/finanzas/liquidaciones/historial')}>
          Ver historial
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4 rounded-lg border bg-card p-4">
        <div className="w-64">
            <Select value={cohorteId} onValueChange={setCohorteId}>
              <SelectTrigger>
                <SelectValue placeholder="Seleccionar cohorte" />
              </SelectTrigger>
              <SelectContent>
                {loadingCohortes ? (
                  <SelectItem value="__loading__" disabled>Cargando...</SelectItem>
                ) : (
                  (cohortes ?? []).map((c) => (
                    <SelectItem key={c.id} value={c.id}>
                      {c.carrera_nombre ? `${c.nombre} · ${c.carrera_nombre}` : c.nombre}
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
        </div>
        <Input
          type="month"
          placeholder="Período"
          value={periodo}
          onChange={(e) => setPeriodo(e.target.value)}
          className="w-40"
        />
      </div>

      {/* Results */}
      {!cohorteId || !periodo ? (
        <EmptyState
          title="Seleccioná un cohorte y período"
          description="Usá los filtros de arriba para ver las liquidaciones"
        />
      ) : isLoading ? (
        <Spinner variant="full-page" size="lg" />
      ) : error ? (
        <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
          <p className="text-sm text-destructive">{error.message || 'Error al cargar liquidaciones'}</p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Reintentar
          </Button>
        </div>
      ) : previewData && previewData.items.length > 0 ? (
        <>
          <LiquidacionKPICards kpis={previewData.kpis} />
          <div className="flex items-center justify-between">
            <LiquidacionSegmentFilter value={segmento} onChange={setSegmento} counts={segmentCounts} />
          </div>
          <LiquidacionPreviewTable
            items={filteredItems}
            isLoading={false}
            error={null}
            onRowClick={(item) => navigate(`/finanzas/liquidaciones/${item.id}`)}
            onCerrarLiquidacion={(id) => setLiquidacionToClose(id)}
          />
        </>
      ) : (
        <EmptyState
          title="No hay liquidaciones para este período"
          description="Probá con otro cohorte o período"
        />
      )}

      <ConfirmDialog
        open={!!liquidacionToClose}
        onOpenChange={() => setLiquidacionToClose(null)}
        title="Cerrar liquidación"
        description="¿Estás seguro de cerrar esta liquidación? La acción no se puede deshacer."
        confirmLabel="Cerrar"
        variant="destructive"
        onConfirm={handleCerrar}
        isLoading={cerrarMutation.isPending}
      />
    </div>
  )
}
