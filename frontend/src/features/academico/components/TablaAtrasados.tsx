import { useState } from 'react'
import {
  ChevronDown,
  ChevronRight,
  AlertTriangle,
  RefreshCw,
} from 'lucide-react'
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
import { useAtrasados } from '@/features/academico/hooks'
import type { AlumnoAtrasado } from '@/features/academico/types'

interface TablaAtrasadosProps {
  materiaId: string
}

export function TablaAtrasados({ materiaId }: TablaAtrasadosProps) {
  const { data, isLoading, isError, refetch } = useAtrasados(materiaId)
  const [expandedRow, setExpandedRow] = useState<string | null>(null)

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
        <p className="text-sm font-medium">Error al cargar atrasados</p>
        <p className="text-xs text-muted-foreground">
          Error al obtener datos
        </p>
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
        title="No hay alumnos atrasados"
        description="Todos los alumnos están por encima del umbral de aprobación"
        icon={<Badge variant="success">Al día</Badge>}
      />
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-8" />
            <TableHead>Legajo</TableHead>
            <TableHead>Nombre</TableHead>
            <TableHead>% Aprobación</TableHead>
            <TableHead>Actividades faltantes</TableHead>
            <TableHead>Última actividad</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((alumno: AlumnoAtrasado) => (
            <>
              <TableRow
                key={alumno.legajo}
                className="cursor-pointer"
                onClick={() =>
                  setExpandedRow(
                    expandedRow === alumno.legajo ? null : alumno.legajo,
                  )
                }
              >
                <TableCell>
                  {expandedRow === alumno.legajo ? (
                    <ChevronDown className="h-4 w-4" />
                  ) : (
                    <ChevronRight className="h-4 w-4" />
                  )}
                </TableCell>
                <TableCell className="font-mono text-xs">
                  {alumno.legajo}
                </TableCell>
                <TableCell className="font-medium">
                  {alumno.apellido}, {alumno.nombre}
                </TableCell>
                <TableCell>
                  <Badge
                    variant={
                      alumno.porcentaje_aprobacion < 30
                        ? 'destructive'
                        : 'warning'
                    }
                  >
                    {alumno.porcentaje_aprobacion}%
                  </Badge>
                </TableCell>
                <TableCell>
                  <span className="text-sm">
                    {alumno.actividades_faltantes.length} actividades
                  </span>
                </TableCell>
                <TableCell className="text-sm text-muted-foreground">
                  {alumno.ultima_actividad || '—'}
                </TableCell>
              </TableRow>
              {expandedRow === alumno.legajo && (
                <TableRow key={`${alumno.legajo}-detalle`}>
                  <TableCell />
                  <TableCell colSpan={5}>
                    <div className="space-y-2 py-2">
                      <p className="text-sm font-medium text-muted-foreground">
                        Detalle de actividades
                      </p>
                      <div className="rounded-md bg-muted/50 p-3">
                        <Table>
                          <TableHeader>
                            <TableRow>
                              <TableHead>Actividad</TableHead>
                              <TableHead>Nota</TableHead>
                              <TableHead>Fecha</TableHead>
                              <TableHead>Estado</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {alumno.actividades_faltantes.map((act, idx) => (
                              <TableRow key={idx}>
                                <TableCell>{act.nombre}</TableCell>
                                <TableCell>
                                  {act.nota !== null ? act.nota : '—'}
                                </TableCell>
                                <TableCell>{act.fecha || '—'}</TableCell>
                                <TableCell>
                                  <Badge
                                    variant={
                                      act.estado === 'aprobado'
                                        ? 'success'
                                        : act.estado === 'desaprobado'
                                          ? 'destructive'
                                          : 'secondary'
                                    }
                                  >
                                    {act.estado}
                                  </Badge>
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </div>
                    </div>
                  </TableCell>
                </TableRow>
              )}
            </>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
