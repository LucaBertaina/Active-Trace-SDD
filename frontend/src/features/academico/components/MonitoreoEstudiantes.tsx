import { useState, useMemo } from 'react'
import { Search, RefreshCw, AlertCircle } from 'lucide-react'
import { Input } from '@/shared/components/ui/input'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/Spinner'
import { EmptyState } from '@/shared/components/EmptyState'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { useMonitoreo } from '@/features/academico/hooks'
import type { MonitoreoEstudiante } from '@/features/academico/types'

const ESTADO_OPTIONS = [
  { value: 'todos', label: 'Todos' },
  { value: 'Al día', label: 'Al día' },
  { value: 'Atrasado', label: 'Atrasado' },
  { value: 'Sin entregas', label: 'Sin entregas' },
] as const

const ESTADO_BADGE = {
  'Al día': 'success' as const,
  Atrasado: 'warning' as const,
  'Sin entregas': 'secondary' as const,
}

interface MonitoreoEstudiantesProps {
  materiaId: string
}

export function MonitoreoEstudiantes({
  materiaId,
}: MonitoreoEstudiantesProps) {
  const { data, isLoading, isError, refetch, isFetching } =
    useMonitoreo(materiaId)

  const [search, setSearch] = useState('')
  const [estadoFilter, setEstadoFilter] = useState('todos')

  const filtered = useMemo(() => {
    if (!data) return []
    return data.filter((est: MonitoreoEstudiante) => {
      const matchesSearch =
        !search ||
        est.nombre.toLowerCase().includes(search.toLowerCase()) ||
        est.apellido.toLowerCase().includes(search.toLowerCase()) ||
        est.legajo.toLowerCase().includes(search.toLowerCase())

      const matchesEstado =
        estadoFilter === 'todos' || est.estado === estadoFilter

      return matchesSearch && matchesEstado
    })
  }, [data, search, estadoFilter])

  if (isLoading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner size="md" />
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center gap-3 py-8 text-center">
        <AlertCircle className="h-8 w-8 text-destructive" />
        <p className="text-sm font-medium">
          Error al cargar monitoreo
        </p>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="mr-2 h-4 w-4" />
          Reintentar
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Buscar por nombre o legajo..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-8"
          />
        </div>
        <Select value={estadoFilter} onValueChange={setEstadoFilter}>
          <SelectTrigger className="w-[160px]">
            <SelectValue placeholder="Filtrar por estado" />
          </SelectTrigger>
          <SelectContent>
            {ESTADO_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {isFetching && (
          <div className="flex items-center gap-1 text-xs text-muted-foreground">
            <Spinner size="sm" />
            Actualizando...
          </div>
        )}
      </div>

      {/* Table */}
      {filtered.length === 0 ? (
        <EmptyState
          title="No se encontraron estudiantes"
          description={
            search || estadoFilter !== 'todos'
              ? 'Ajustá los filtros para ver más resultados'
              : 'No hay datos de monitoreo disponibles'
          }
        />
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Legajo</TableHead>
                <TableHead>Nombre</TableHead>
                <TableHead className="text-center">
                  Entregadas
                </TableHead>
                <TableHead className="text-center">
                  Corregidas
                </TableHead>
                <TableHead>Última entrega</TableHead>
                <TableHead>Estado</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((est: MonitoreoEstudiante) => (
                <TableRow key={est.legajo}>
                  <TableCell className="font-mono text-xs">
                    {est.legajo}
                  </TableCell>
                  <TableCell className="font-medium">
                    {est.apellido}, {est.nombre}
                  </TableCell>
                  <TableCell className="text-center">
                    {est.actividades_entregadas}
                  </TableCell>
                  <TableCell className="text-center">
                    {est.actividades_corregidas}
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {est.ultima_entrega || '—'}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        ESTADO_BADGE[est.estado] || 'secondary'
                      }
                    >
                      {est.estado}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>
          {filtered.length} de {data?.length || 0} estudiantes
        </span>
        <span className="flex items-center gap-1">
          <RefreshCw className="h-3 w-3" />
          Actualización automática cada 30s
        </span>
      </div>
    </div>
  )
}
