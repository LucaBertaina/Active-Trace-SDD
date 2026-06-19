import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { ArrowLeft } from 'lucide-react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import {
  useAccionesPorDia,
  useEstadoComunicaciones,
  useInteracciones,
  useUltimasAcciones,
} from '@/features/admin/hooks/useAuditoria'
import { AccionesPorDiaChart } from '@/features/admin/components/AccionesPorDiaChart'
import { EstadoComunicacionesTable } from '@/features/admin/components/EstadoComunicacionesTable'
import { AuditFilterBar } from '@/features/admin/components/AuditFilterBar'

export default function AuditoriaDashboardPage() {
  const navigate = useNavigate()
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')

  const filters = {
    ...(desde ? { desde } : {}),
    ...(hasta ? { hasta } : {}),
  }

  const accionesQuery = useAccionesPorDia(filters)
  const comunicacionesQuery = useEstadoComunicaciones(filters)
  const interaccionesQuery = useInteracciones(filters)
  const ultimasAccionesQuery = useUltimasAcciones(filters)

  const handleClearFilters = () => {
    setDesde('')
    setHasta('')
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate('/admin')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="font-heading text-2xl font-semibold tracking-tight">
              Panel de Auditoría
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Métricas y monitoreo de actividad del sistema
            </p>
          </div>
        </div>
        <Button variant="outline" onClick={() => navigate('/admin/auditoria/log')}>
          Ver log completo
        </Button>
      </div>

      {/* Filters */}
      <AuditFilterBar
        desde={desde}
        hasta={hasta}
        materiaId=""
        actorId=""
        onDesdeChange={setDesde}
        onHastaChange={setHasta}
        onMateriaIdChange={() => {}}
        onActorIdChange={() => {}}
        onClear={handleClearFilters}
      />

      {/* Charts & tables */}
      <AccionesPorDiaChart
        data={accionesQuery.data}
        isLoading={accionesQuery.isLoading}
        error={accionesQuery.error ? 'Error al cargar acciones por día' : null}
        onRetry={() => accionesQuery.refetch()}
      />

      <EstadoComunicacionesTable
        data={comunicacionesQuery.data}
        isLoading={comunicacionesQuery.isLoading}
        error={comunicacionesQuery.error ? 'Error al cargar comunicaciones' : null}
        onRetry={() => comunicacionesQuery.refetch()}
      />

      {/* Interacciones table */}
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-sm font-medium">
            Interacciones por docente × materia
          </CardTitle>
        </CardHeader>
        <CardContent>
          {interaccionesQuery.isLoading ? (
            <Spinner variant="inline" size="sm" />
          ) : interaccionesQuery.error ? (
            <div className="flex flex-col items-center gap-2 py-4">
              <p className="text-xs text-destructive">Error al cargar interacciones</p>
              <Button variant="outline" size="sm" onClick={() => interaccionesQuery.refetch()}>
                Reintentar
              </Button>
            </div>
          ) : interaccionesQuery.data && interaccionesQuery.data.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Docente</TableHead>
                  <TableHead>Materia</TableHead>
                  <TableHead>Acción</TableHead>
                  <TableHead className="text-right">Cantidad</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {interaccionesQuery.data.map((item, idx) => (
                  <TableRow key={idx} className="hover:bg-primary/2">
                    <TableCell className="font-medium">{item.actor_nombre}</TableCell>
                    <TableCell>{item.materia_nombre || '—'}</TableCell>
                    <TableCell>
                      <code className="rounded bg-muted px-1.5 py-0.5 text-xs">{item.accion}</code>
                    </TableCell>
                    <TableCell className="text-right font-mono text-sm">{item.total}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <p className="py-8 text-center text-sm text-muted-foreground">
              Sin datos de interacciones
            </p>
          )}
        </CardContent>
      </Card>

      {/* Últimas acciones — Vanguard Timeline */}
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-sm font-medium">
            Últimas acciones
          </CardTitle>
        </CardHeader>
        <CardContent>
          {ultimasAccionesQuery.isLoading ? (
            <Spinner variant="inline" size="sm" />
          ) : ultimasAccionesQuery.error ? (
            <div className="flex flex-col items-center gap-2 py-4">
              <p className="text-xs text-destructive">Error al cargar últimas acciones</p>
              <Button variant="outline" size="sm" onClick={() => ultimasAccionesQuery.refetch()}>
                Reintentar
              </Button>
            </div>
          ) : ultimasAccionesQuery.data && ultimasAccionesQuery.data.length > 0 ? (
            <div className="space-y-4">
              {ultimasAccionesQuery.data.map((entry) => (
                <div key={entry.id} className="relative flex items-start gap-4 pl-5 before:absolute before:left-[7px] before:top-3 before:h-full before:w-px before:bg-border last:before:hidden">
                  <div className="absolute left-0 top-[10px] h-3 w-3 rounded-full border-2 border-primary bg-background" />
                  <div className="flex-1 space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">
                        {new Date(entry.fecha_hora).toLocaleString('es-AR')}
                      </span>
                      <code className="rounded bg-muted px-1.5 py-0.5 text-xs font-mono">
                        {entry.accion}
                      </code>
                    </div>
                    <p className="text-sm font-medium">{entry.actor}</p>
                    <p className="text-sm text-muted-foreground">
                      {typeof entry.detalle === 'string' ? entry.detalle : JSON.stringify(entry.detalle)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-8 text-center text-sm text-muted-foreground">
              Sin acciones registradas
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
