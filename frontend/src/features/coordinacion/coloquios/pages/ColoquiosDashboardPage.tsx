import { useState } from 'react'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { MetricasCards } from '@/features/coordinacion/coloquios/components/MetricasCards'
import { MetricasCharts } from '@/features/coordinacion/coloquios/components/MetricasCharts'
import { ConvocatoriasTable } from '@/features/coordinacion/coloquios/components/ConvocatoriasTable'
import { AgendaView } from '@/features/coordinacion/coloquios/components/AgendaView'
import {
  useMetricasColoquios,
  useConvocatorias,
  useDeleteConvocatoria,
  useAgendaColoquios,
} from '@/features/coordinacion/coloquios/hooks/useColoquios'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { toast } from 'sonner'
import type { Convocatoria } from '@/features/coordinacion/coloquios/types'

export default function ColoquiosDashboardPage() {
  const [deleteConvocatoria, setDeleteConvocatoria] = useState<Convocatoria | null>(null)

  const { data: metricas, isLoading: loadingMetricas, error: errorMetricas } = useMetricasColoquios()
  const { data: convocatorias, isLoading: loadingConvocatorias, error: errorConvocatorias, refetch: refetchConvocatorias } = useConvocatorias()
  const { data: agenda, isLoading: loadingAgenda, error: errorAgenda, refetch: refetchAgenda } = useAgendaColoquios()
  const deleteMutation = useDeleteConvocatoria()

  const handleEdit = (_convocatoria: Convocatoria) => {
    toast.info('Edición de convocatoria próximamente')
  }

  const handleImport = (_convocatoria: Convocatoria) => {
    toast.info('Importación de alumnos próximamente')
  }

  const handleDelete = async () => {
    if (!deleteConvocatoria) return
    try {
      await deleteMutation.mutateAsync(deleteConvocatoria.id)
      toast.success('Convocatoria cerrada correctamente')
      setDeleteConvocatoria(null)
    } catch {
      toast.error('Error al cerrar convocatoria')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Coloquios</h1>
        <p className="text-sm text-muted-foreground">
          Gestión de coloquios, convocatorias y agenda
        </p>
      </div>

      {/* Métricas */}
      <MetricasCards
        data={metricas}
        isLoading={loadingMetricas}
        error={errorMetricas ? 'Error al cargar métricas' : null}
      />

      {/* Charts */}
      <MetricasCharts data={metricas} isLoading={loadingMetricas} />

      {/* Tabs para convocatorias y agenda */}
      <Tabs defaultValue="convocatorias">
        <TabsList>
          <TabsTrigger value="convocatorias">Convocatorias</TabsTrigger>
          <TabsTrigger value="agenda">Agenda</TabsTrigger>
        </TabsList>

        <TabsContent value="convocatorias" className="mt-4">
          <ConvocatoriasTable
            data={convocatorias ?? []}
            isLoading={loadingConvocatorias}
            error={errorConvocatorias ? 'Error al cargar convocatorias' : null}
            onRetry={refetchConvocatorias}
            onEdit={handleEdit}
            onDelete={setDeleteConvocatoria}
            onImport={handleImport}
          />
        </TabsContent>

        <TabsContent value="agenda" className="mt-4">
          <AgendaView
            data={agenda ?? []}
            isLoading={loadingAgenda}
            error={errorAgenda ? 'Error al cargar agenda' : null}
            onRetry={refetchAgenda}
          />
        </TabsContent>
      </Tabs>

      <ConfirmDialog
        open={!!deleteConvocatoria}
        onOpenChange={() => setDeleteConvocatoria(null)}
        title="Cerrar convocatoria"
        description="¿Estás seguro de cerrar esta convocatoria? Los alumnos no podrán realizar nuevas reservas."
        confirmLabel="Cerrar"
        variant="destructive"
        onConfirm={handleDelete}
        isLoading={deleteMutation.isPending}
      />
    </div>
  )
}
