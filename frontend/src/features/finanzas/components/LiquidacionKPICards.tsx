import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import type { LiquidacionPreviewKPIs } from '@/features/finanzas/types'

interface LiquidacionKPICardsProps {
  kpis: LiquidacionPreviewKPIs
}

export function LiquidacionKPICards({ kpis }: LiquidacionKPICardsProps) {
  return (
    <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-5">
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total sin factura</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">
            ${kpis.total_sin_factura.toLocaleString('es-AR')}
          </div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total con factura</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">
            ${kpis.total_con_factura.toLocaleString('es-AR')}
          </div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Docentes</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{kpis.cantidad_docentes}</div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">NEXOS</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{kpis.cantidad_nexos}</div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Excluidos</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{kpis.cantidad_excluidos_por_factura}</div>
        </CardContent>
      </Card>
    </div>
  )
}
