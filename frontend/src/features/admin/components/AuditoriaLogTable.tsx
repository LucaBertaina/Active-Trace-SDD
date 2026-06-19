import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import { Button } from '@/shared/components/ui/button'
import type { UltimasAccionesEntry } from '@/features/admin/types'

interface AuditoriaLogTableProps {
  data?: UltimasAccionesEntry[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
}

export function AuditoriaLogTable({ data, isLoading, error, onRetry }: AuditoriaLogTableProps) {
  if (isLoading) return <Spinner variant="full-page" size="lg" />
  if (error) {
    return (
      <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
        <p className="text-sm text-destructive">{error}</p>
        {onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Reintentar</Button>}
      </div>
    )
  }
  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-center">
        <p className="text-sm text-muted-foreground">No hay registros de auditoría</p>
      </div>
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Fecha/Hora</TableHead>
            <TableHead>Actor</TableHead>
            <TableHead>Acción</TableHead>
            <TableHead>Materia</TableHead>
            <TableHead>Detalle</TableHead>
            <TableHead>IP</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((entry) => (
            <TableRow key={entry.id}>
              <TableCell className="whitespace-nowrap text-sm">
                {new Date(entry.fecha_hora).toLocaleString('es-AR')}
              </TableCell>
              <TableCell className="font-medium">{entry.actor}</TableCell>
              <TableCell>
                <code className="rounded bg-muted px-1.5 py-0.5 text-xs">{entry.accion}</code>
              </TableCell>
              <TableCell>{entry.materia || '—'}</TableCell>
              <TableCell className="max-w-xs truncate text-sm text-muted-foreground">
                {typeof entry.detalle === 'string' ? entry.detalle : JSON.stringify(entry.detalle)}
              </TableCell>
              <TableCell className="font-mono text-xs">{entry.ip || '—'}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
