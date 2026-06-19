import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Spinner } from '@/shared/components/Spinner'
import { Button } from '@/shared/components/ui/button'
import type { AccionesPorDia } from '@/features/admin/types'

interface AccionesPorDiaChartProps {
  data?: AccionesPorDia[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
}

export function AccionesPorDiaChart({ data, isLoading, error, onRetry }: AccionesPorDiaChartProps) {
  const maxCantidad = data ? Math.max(...data.map((d) => d.total), 1) : 1

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-medium">Acciones por día</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <Spinner variant="inline" size="sm" />
        ) : error ? (
          <div className="flex flex-col items-center gap-2 py-4">
            <p className="text-xs text-destructive">{error}</p>
            {onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Reintentar</Button>}
          </div>
        ) : data && data.length > 0 ? (
          <div className="flex items-end gap-1" style={{ height: '120px' }}>
            {data.map((item) => (
              <div
                key={item.fecha}
                className="flex flex-1 flex-col justify-end items-center gap-1"
                style={{ height: '100%' }}
              >
                <div
                  className="w-full rounded-t bg-primary/80 transition-all hover:bg-primary"
                  style={{
                    height: `${Math.max((item.total / maxCantidad) * 100, 4)}%`,
                  }}
                  title={`${item.fecha}: ${item.total} acciones`}
                />
                <span className="text-[10px] text-muted-foreground">
                  {new Date(item.fecha).toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit' })}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="py-8 text-center text-sm text-muted-foreground">Sin datos</p>
        )}
      </CardContent>
    </Card>
  )
}
