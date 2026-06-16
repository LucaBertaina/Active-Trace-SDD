import { useSearchParams } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Download } from 'lucide-react'
import { MonitorTable } from '@/features/coordinacion/monitores/components/MonitorTable'
import { MonitorFiltros } from '@/features/coordinacion/monitores/components/MonitorFiltros'
import { useMonitores, useExportarMonitores } from '@/features/coordinacion/monitores/hooks/useMonitores'

export default function MonitorGeneralPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const exportMutation = useExportarMonitores()

  const filters: Record<string, string> = {
    busqueda: searchParams.get('busqueda') ?? '',
    materia: searchParams.get('materia') ?? '',
    regional: searchParams.get('regional') ?? '',
    comision: searchParams.get('comision') ?? '',
    estado: searchParams.get('estado') ?? '',
    fecha_desde: searchParams.get('fecha_desde') ?? '',
    fecha_hasta: searchParams.get('fecha_hasta') ?? '',
  }

  const apiFilters = {
    ...Object.fromEntries(
      Object.entries(filters).filter(([, v]) => v !== ''),
    ),
  }

  const { data: alumnos, isLoading, error, refetch } = useMonitores(
    Object.keys(apiFilters).length > 0 ? apiFilters : undefined,
  )

  const handleFilterChange = (key: string, value: string) => {
    const params = new URLSearchParams(searchParams)
    if (value) {
      params.set(key, value)
    } else {
      params.delete(key)
    }
    setSearchParams(params, { replace: true })
  }

  const handleClearFilters = () => {
    setSearchParams({}, { replace: true })
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Monitor General</h1>
          <p className="text-sm text-muted-foreground">
            Vista transversal del estado de todos los alumnos
          </p>
        </div>
        <Button
          variant="outline"
          onClick={() => exportMutation.mutate(apiFilters)}
          disabled={exportMutation.isPending}
        >
          <Download className="mr-2 h-4 w-4" />
          Exportar
        </Button>
      </div>

      <MonitorFiltros
        filters={filters}
        onFilterChange={handleFilterChange}
        onClear={handleClearFilters}
      />

      <MonitorTable
        data={alumnos ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar datos del monitor' : null}
        onRetry={refetch}
      />
    </div>
  )
}
