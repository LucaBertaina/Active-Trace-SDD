import { AlertTriangle, RefreshCw } from 'lucide-react'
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
import { useNotasFinales } from '@/features/academico/hooks'
import type { NotaFinal } from '@/features/academico/types'

interface NotasFinalesProps {
  materiaId: string
}

export function NotasFinales({ materiaId }: NotasFinalesProps) {
  const { data, isLoading, isError, refetch } = useNotasFinales(materiaId)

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
        <p className="text-sm font-medium">Error al cargar notas finales</p>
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
        title="Sin notas finales"
        description="No hay datos suficientes para calcular notas finales"
      />
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Legajo</TableHead>
            <TableHead>Nombre</TableHead>
            <TableHead className="text-right">Nota Final</TableHead>
            <TableHead>Estado</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((nota: NotaFinal) => (
            <TableRow key={nota.legajo}>
              <TableCell className="font-mono text-xs">
                {nota.legajo}
              </TableCell>
              <TableCell className="font-medium">
                {nota.apellido}, {nota.nombre}
              </TableCell>
              <TableCell className="text-right font-medium text-lg">
                {nota.nota_final.toFixed(1)}
              </TableCell>
              <TableCell>
                <Badge
                  variant={
                    nota.estado === 'Aprobado' ? 'success' : 'destructive'
                  }
                >
                  {nota.estado}
                </Badge>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
