import { Trophy, AlertTriangle, RefreshCw } from 'lucide-react'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/Spinner'
import { EmptyState } from '@/shared/components/EmptyState'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { useRanking } from '@/features/academico/hooks'
import type { RankingEntry } from '@/features/academico/types'
import { cn } from '@/lib/utils'

const MEDAL_COLORS = {
  1: 'text-yellow-500',
  2: 'text-gray-400',
  3: 'text-amber-600',
} as const

const MEDAL_BG = {
  1: 'bg-yellow-50 dark:bg-yellow-950/30',
  2: 'bg-gray-50 dark:bg-gray-900/30',
  3: 'bg-amber-50 dark:bg-amber-950/30',
} as const

interface TablaRankingProps {
  materiaId: string
}

export function TablaRanking({ materiaId }: TablaRankingProps) {
  const { data, isLoading, isError, refetch } = useRanking(materiaId)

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
        <AlertTriangle className="h-8 w-8 text-destructive" />
        <p className="text-sm font-medium">Error al cargar ranking</p>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="mr-2 h-4 w-4" />
          Reintentar
        </Button>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <EmptyState
        title="Sin datos de ranking"
        description="No hay actividades calificadas para mostrar"
      />
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-16 text-center">#</TableHead>
            <TableHead>Legajo</TableHead>
            <TableHead>Nombre</TableHead>
            <TableHead className="text-right">
              Actividades aprobadas
            </TableHead>
            <TableHead className="text-right">% del total</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((entry: RankingEntry) => (
            <TableRow
              key={entry.posicion}
              className={cn(
                entry.posicion <= 3 && MEDAL_BG[entry.posicion as keyof typeof MEDAL_BG],
              )}
            >
              <TableCell className="text-center">
                {entry.posicion <= 3 ? (
                  <Trophy
                    className={cn(
                      'inline-block h-5 w-5',
                      MEDAL_COLORS[entry.posicion as keyof typeof MEDAL_COLORS],
                    )}
                  />
                ) : (
                  <span className="text-muted-foreground">
                    {entry.posicion}
                  </span>
                )}
              </TableCell>
              <TableCell className="font-mono text-xs">
                {entry.legajo}
              </TableCell>
              <TableCell className="font-medium">
                {entry.apellido}, {entry.nombre}
              </TableCell>
              <TableCell className="text-right">
                <Badge variant="success">
                  {entry.actividades_aprobadas}/{entry.total_actividades}
                </Badge>
              </TableCell>
              <TableCell className="text-right font-medium">
                {entry.porcentaje}%
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
