import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/shared/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/components/ui/select'
import { Input } from '@/shared/components/ui/input'
import { Spinner } from '@/shared/components/Spinner'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { FacturaForm } from '@/features/finanzas/components/FacturaForm'
import { FacturaEstadoBadge } from '@/features/finanzas/components/FacturaEstadoBadge'
import { useFacturasList, useCrearFactura, useCambiarEstadoFactura } from '@/features/finanzas/hooks/useFacturas'
import { toast } from 'sonner'
import { ChevronLeft, ChevronRight, Plus, CheckCircle } from 'lucide-react'
import type { FacturaFormData } from '@/features/finanzas/types'

export default function FacturasPage() {
  const [page, setPage] = useState(1)
  const [estadoFilter, setEstadoFilter] = useState('')
  const [periodoFilter, setPeriodoFilter] = useState('')
  const [createDialogOpen, setCreateDialogOpen] = useState(false)
  const [marcarAbonada, setMarcarAbonada] = useState<string | null>(null)
  const limit = 20

  const filters: Record<string, unknown> = { limit, offset: (page - 1) * limit }
  if (estadoFilter) filters.estado = estadoFilter
  if (periodoFilter) filters.periodo = periodoFilter

  const { data, isLoading, isError, error, refetch } = useFacturasList(filters)
  const crearMutation = useCrearFactura()
  const cambiarEstadoMutation = useCambiarEstadoFactura()

  const totalPages = data ? Math.ceil(data.total / limit) : 1

  const handleCrear = async (formData: FacturaFormData) => {
    try {
      await crearMutation.mutateAsync(formData)
      toast.success('Factura creada correctamente')
      setCreateDialogOpen(false)
    } catch {
      toast.error('Error al crear factura')
    }
  }

  const handleMarcarAbonada = async () => {
    if (!marcarAbonada) return
    try {
      await cambiarEstadoMutation.mutateAsync({ id: marcarAbonada, estado: 'ABONADA' })
      toast.success('Factura marcada como abonada')
      setMarcarAbonada(null)
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || 'Error al cambiar estado')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Facturas</h1>
          <p className="text-sm text-muted-foreground">
            Gestión de facturas de docentes facturantes
          </p>
        </div>
        <Button onClick={() => setCreateDialogOpen(true)}>
          <Plus className="mr-2 h-4 w-4" />
          Nueva factura
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4">
        <Input
          type="month"
          placeholder="Período"
          value={periodoFilter}
          onChange={(e) => { setPeriodoFilter(e.target.value); setPage(1) }}
          className="w-40"
        />
        <Select value={estadoFilter} onValueChange={(v) => { setEstadoFilter(v); setPage(1) }}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Todos los estados" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">Todos los estados</SelectItem>
            <SelectItem value="PENDIENTE">Pendiente</SelectItem>
            <SelectItem value="ABONADA">Abonada</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Table */}
      {isLoading ? (
        <Spinner variant="full-page" size="lg" />
      ) : isError ? (
        <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
          <p className="text-sm text-destructive">
            {(error as { message?: string })?.message || 'Error al cargar facturas'}
          </p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>Reintentar</Button>
        </div>
      ) : data && data.data.length > 0 ? (
        <>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Usuario</TableHead>
                  <TableHead>Período</TableHead>
                  <TableHead className="text-right">Monto</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead>Fecha creación</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.data.map((factura) => (
                  <TableRow key={factura.id}>
                    <TableCell className="font-medium">
                      {factura.usuario_apellido}, {factura.usuario_nombre}
                    </TableCell>
                    <TableCell>{factura.periodo}</TableCell>
                    <TableCell className="text-right font-medium">
                      ${factura.monto.toLocaleString('es-AR')}
                    </TableCell>
                    <TableCell>
                      <FacturaEstadoBadge estado={factura.estado} />
                    </TableCell>
                    <TableCell>{new Date(factura.fecha_creacion).toLocaleDateString('es-AR')}</TableCell>
                    <TableCell className="text-right">
                      {factura.estado === 'PENDIENTE' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setMarcarAbonada(factura.id)}
                        >
                          <CheckCircle className="mr-1 h-3 w-3" />
                          Marcar como Abonada
                        </Button>
                      )}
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
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1}>
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page >= totalPages}>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </>
      ) : (
        <div className="flex flex-col items-center gap-2 py-12 text-center">
          <p className="text-sm text-muted-foreground">No hay facturas registradas</p>
        </div>
      )}

      {/* Create Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Nueva factura</DialogTitle>
            <DialogDescription>Completá los datos para crear una nueva factura</DialogDescription>
          </DialogHeader>
          <FacturaForm onSubmit={handleCrear} isSubmitting={crearMutation.isPending} />
        </DialogContent>
      </Dialog>

      {/* Confirm Marcar Abonada */}
      <ConfirmDialog
        open={!!marcarAbonada}
        onOpenChange={() => setMarcarAbonada(null)}
        title="Marcar como abonada"
        description="¿Estás seguro de marcar esta factura como abonada?"
        confirmLabel="Confirmar"
        onConfirm={handleMarcarAbonada}
        isLoading={cambiarEstadoMutation.isPending}
      />
    </div>
  )
}
