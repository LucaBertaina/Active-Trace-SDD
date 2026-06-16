import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, AlertCircle, RefreshCw } from 'lucide-react'
import { Input } from '@/shared/components/ui/input'
import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/Spinner'
import { EmptyState } from '@/shared/components/EmptyState'
import { ComisionCard } from '@/features/academico/components/ComisionCard'
import { useComisiones } from '@/features/academico/hooks'

export default function ComisionListPage() {
  const navigate = useNavigate()
  const { data: comisiones, isLoading, isError, error, refetch } = useComisiones()
  const [search, setSearch] = useState('')

  const filtered = useMemo(() => {
    if (!comisiones) return []
    if (!search) return comisiones
    const q = search.toLowerCase()
    return comisiones.filter((c) =>
      c.materia_nombre.toLowerCase().includes(q),
    )
  }, [comisiones, search])

  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center gap-4 py-20 text-center">
        <AlertCircle className="h-12 w-12 text-destructive" />
        <div>
          <h2 className="text-xl font-semibold">Error al cargar comisiones</h2>
          <p className="text-sm text-muted-foreground">
            {(error as Error)?.message ||
              'No se pudieron cargar tus comisiones'}
          </p>
        </div>
        <Button onClick={() => refetch()}>
          <RefreshCw className="mr-2 h-4 w-4" />
          Reintentar
        </Button>
      </div>
    )
  }

  if (!comisiones || comisiones.length === 0) {
    return (
      <EmptyState
        title="No tenés comisiones asignadas"
        description="Cuando te asignen una comisión, la vas a ver acá"
        action={{
          label: 'Ir al dashboard',
          onClick: () => navigate('/dashboard'),
        }}
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Mis comisiones</h1>
        <p className="text-muted-foreground">
          Seleccioná una comisión para ver su detalle
        </p>
      </div>

      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Filtrar por nombre de materia..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-8"
        />
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No se encontraron comisiones"
          description="Probá con otro término de búsqueda"
          action={{
            label: 'Limpiar filtro',
            onClick: () => setSearch(''),
          }}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((comision) => (
            <ComisionCard
              key={comision.materia_id}
              comision={comision}
              onClick={(materiaId) =>
                navigate(`/academico/${materiaId}`)
              }
            />
          ))}
        </div>
      )}
    </div>
  )
}
