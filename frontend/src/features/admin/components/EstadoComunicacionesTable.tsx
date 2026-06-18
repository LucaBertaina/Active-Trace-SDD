import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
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
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import type { EstadoComunicacion } from '@/features/admin/types'

interface EstadoComunicacionesTableProps {
  data?: EstadoComunicacion[]
  isLoading: boolean
  error: string | null
  onRetry?: () => void
}

export function EstadoComunicacionesTable({ data, isLoading, error, onRetry }: EstadoComunicacionesTableProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-medium">Estado de Comunicaciones</CardTitle>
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
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Docente</TableHead>
                <TableHead>Materia</TableHead>
                <TableHead className="text-center">Pendientes</TableHead>
                <TableHead className="text-center">Enviados</TableHead>
                <TableHead className="text-center">Errores</TableHead>
                <TableHead className="text-center">Totales</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((item, idx) => (
                <TableRow key={idx}>
                  <TableCell className="font-medium">{item.docente}</TableCell>
                  <TableCell>{item.materia}</TableCell>
                  <TableCell className="text-center">
                    <StatusBadge variant="warning">{item.pendientes}</StatusBadge>
                  </TableCell>
                  <TableCell className="text-center">
                    <StatusBadge variant="success">{item.enviados}</StatusBadge>
                  </TableCell>
                  <TableCell className="text-center">
                    <StatusBadge variant="error">{item.errores}</StatusBadge>
                  </TableCell>
                  <TableCell className="text-center font-medium">{item.totales}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ) : (
          <p className="py-8 text-center text-sm text-muted-foreground">Sin datos de comunicaciones</p>
        )}
      </CardContent>
    </Card>
  )
}
