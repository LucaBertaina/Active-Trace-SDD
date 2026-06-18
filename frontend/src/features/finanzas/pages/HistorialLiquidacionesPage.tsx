import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import { useLiquidacionesList } from '@/features/finanzas/hooks/useLiquidaciones'
import { useCarreras } from '@/features/admin/hooks/useCarreras'
import { ArrowLeft, ChevronLeft, ChevronRight } from 'lucide-react'

export default function HistorialLiquidacionesPage() {
  const navigate = useNavigate()
  const [cohorteId, setCohorteId] = useState('')
  const [periodo, setPeriodo] = useState('')
  const [estado, setEstado] = useState('')
  const [page, setPage] = useState(1)
  const limit = 20

  const filters: Record<string, unknown> = { limit, offset: (page - 1) * limit }
  if (cohorteId) filters.cohorte_id = cohorteId
  if (periodo) filters.periodo = periodo
  if (estado) filters.estado = estado

  const { data: carreras } = useCarreras()
  const { data, isLoading, isError, error, refetch } = useLiquidacionesList(filters)

  const totalPages = data ? Math.ceil(data.total / limit) : 1

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/finanzas/liquidaciones')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Historial de Liquidaciones</h1>
          <p className="text-sm text-muted-foreground">
            Consultá liquidaciones anteriores con filtros
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4">
        <div className="w-56">
          <Select value={cohorteId} onValueChange={(v) => { setCohorteId(v); setPage(1) }}>
            <SelectTrigger>
              <SelectValue placeholder="Todas las cohortes" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__all__">Todas las cohortes</SelectItem>
              {(carreras ?? []).map((c) => (
                <SelectItem key={c.id} value={c.id}>
                  {c.nombre}
                </SelectItem>
              ))}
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
        <Select value={estado} onValueChange={(v) => { setEstado(v); setPage(1) }}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Todos los estados" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">Todos los estados</SelectItem>
            <SelectItem value="ABIERTA">Abierta</SelectItem>
            <SelectItem value="CERRADA">Cerrada</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Table */}
      {isLoading ? (
        <Spinner variant="full-page" size="lg" />
      ) : isError ? (
        <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
          <p className="text-sm text-destructive">
            {(error as { message?: string })?.message || 'Error al cargar el historial'}
          </p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Reintentar
          </Button>
        </div>
      ) : data && data.data.length > 0 ? (
        <>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Período</TableHead>
                  <TableHead>Docente</TableHead>
                  <TableHead>Rol</TableHead>
                  <TableHead className="text-right">Total</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead />
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.data.map((item) => (
                  <TableRow
                    key={item.id}
                    className="cursor-pointer"
                    onClick={() => navigate(`/finanzas/liquidaciones/${item.id}`)}
                  >
                    <TableCell>{item.periodo}</TableCell>
                    <TableCell className="font-medium">
                      {item.usuario_apellido}, {item.usuario_nombre}
                    </TableCell>
                    <TableCell>{item.rol}</TableCell>
                    <TableCell className="text-right font-medium">
                      ${item.total.toLocaleString('es-AR')}
                    </TableCell>
                    <TableCell>
                      <StatusBadge
                        variant={item.estado === 'CERRADA' ? 'success' : 'pending'}
                      >
                        {item.estado}
                      </StatusBadge>
                    </TableCell>
                    <TableCell>
                      <Button variant="ghost" size="sm">
                        Ver detalle
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                Página {page} de {totalPages} ({data.total} registros)
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                >
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  disabled={page >= totalPages}
                >
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </>
      ) : (
        <div className="flex flex-col items-center gap-2 py-12 text-center">
          <p className="text-sm text-muted-foreground">No se encontraron liquidaciones</p>
        </div>
      )}
    </div>
  )
}
