import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/shared/components/ui/card'
import { Button } from '@/shared/components/ui/button'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { Spinner } from '@/shared/components/Spinner'
import { useLiquidacionDetail, useCerrarLiquidacion } from '@/features/finanzas/hooks/useLiquidaciones'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { toast } from 'sonner'
import { ArrowLeft, Lock } from 'lucide-react'

export default function LiquidacionDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [showConfirm, setShowConfirm] = useState(false)
  const { data: liquidacion, isLoading, isError, error } = useLiquidacionDetail(id ?? '')
  const cerrarMutation = useCerrarLiquidacion()

  const handleCerrar = async () => {
    if (!id) return
    try {
      await cerrarMutation.mutateAsync(id)
      toast.success('Liquidación cerrada correctamente')
      setShowConfirm(false)
    } catch (err: unknown) {
      const apiErr = err as { message?: string }
      toast.error(apiErr?.message || 'Error al cerrar la liquidación')
    }
  }

  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  if (isError || !liquidacion) {
    return (
      <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
        <p className="text-sm text-destructive">
          {(error as { message?: string })?.message || 'No se pudo cargar la liquidación'}
        </p>
        <Button variant="outline" size="sm" onClick={() => navigate('/finanzas/liquidaciones')}>
          Volver
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/finanzas/liquidaciones')}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Detalle de Liquidación</h1>
          <p className="text-sm text-muted-foreground">
            {liquidacion.usuario_apellido}, {liquidacion.usuario_nombre} — {liquidacion.periodo}
          </p>
        </div>
        <div className="ml-auto">
          <StatusBadge
            variant={liquidacion.estado === 'CERRADA' ? 'success' : 'pending'}
          >
            {liquidacion.estado}
          </StatusBadge>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Datos del Docente</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Nombre</span>
              <span className="font-medium">
                {liquidacion.usuario_apellido}, {liquidacion.usuario_nombre}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Rol</span>
              <span>{liquidacion.rol}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Tipo</span>
              <span>{liquidacion.es_nexo ? <Badge variant="info">NEXO</Badge> : 'Docente'}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Montos</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Monto Base</span>
              <span className="font-medium">
                ${liquidacion.monto_base.toLocaleString('es-AR')}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Monto Plus</span>
              <span className="font-medium">
                ${liquidacion.monto_plus.toLocaleString('es-AR')}
              </span>
            </div>
            <div className="flex justify-between border-t pt-2">
              <span className="font-semibold">Total</span>
              <span className="text-xl font-bold">
                ${liquidacion.total.toLocaleString('es-AR')}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Período y Cohorte</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Período</span>
              <span>{liquidacion.periodo}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Cohorte</span>
              <span>{liquidacion.cohorte_nombre}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Estado</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Excluido por factura</span>
              <span>{liquidacion.excluido_por_factura ? 'Sí' : 'No'}</span>
            </div>
            {liquidacion.estado === 'ABIERTA' && (
              <Button
                className="w-full"
                variant="destructive"
                onClick={() => setShowConfirm(true)}
              >
                <Lock className="mr-2 h-4 w-4" />
                Cerrar liquidación
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      {liquidacion.comisiones_detalle && (
        <Card>
          <CardHeader>
            <CardTitle>Detalle de Comisiones</CardTitle>
            <CardDescription>Información adicional de las comisiones asociadas</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm">{liquidacion.comisiones_detalle}</p>
          </CardContent>
        </Card>
      )}

      <ConfirmDialog
        open={showConfirm}
        onOpenChange={setShowConfirm}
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
