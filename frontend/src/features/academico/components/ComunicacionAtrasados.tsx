import { useState } from 'react'
import {
  Send,
  Eye,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  History,
} from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Badge } from '@/shared/components/ui/badge'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Spinner } from '@/shared/components/Spinner'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { useAtrasados, useComunicacion } from '@/features/academico/hooks'
import type { AlumnoAtrasado } from '@/features/academico/types'

const STATUS_CONFIG = {
  Pending: { icon: Clock, variant: 'warning' as const, label: 'Pendiente' },
  Sending: {
    icon: Loader2,
    variant: 'info' as const,
    label: 'Enviando',
  },
  OK: {
    icon: CheckCircle2,
    variant: 'success' as const,
    label: 'Enviado',
  },
  Failed: {
    icon: XCircle,
    variant: 'destructive' as const,
    label: 'Fallido',
  },
} as const

interface ComunicacionAtrasadosProps {
  materiaId: string
}

export function ComunicacionAtrasados({
  materiaId,
}: ComunicacionAtrasadosProps) {
  const { data: atrasados } = useAtrasados(materiaId)
  const {
    preview: previewMutation,
    send: sendMutation,
    tracking,
    isTracking,
    stopTracking,
    isSending,
    previewData,
    isPreviewing,
  } = useComunicacion(materiaId)

  const [selectedStudents, setSelectedStudents] = useState<Set<string>>(
    new Set(),
  )
  const [showPreview, setShowPreview] = useState(false)
  const [showHistory, setShowHistory] = useState(false)
  const [sendError, setSendError] = useState<string | null>(null)

  const toggleStudent = (legajo: string) => {
    setSelectedStudents((prev) => {
      const next = new Set(prev)
      if (next.has(legajo)) next.delete(legajo)
      else next.add(legajo)
      return next
    })
  }

  const toggleAll = () => {
    if (!atrasados) return
    if (selectedStudents.size === atrasados.length) {
      setSelectedStudents(new Set())
    } else {
      setSelectedStudents(new Set(atrasados.map((a) => a.legajo)))
    }
  }

  const handlePreview = async () => {
    if (selectedStudents.size === 0 || !atrasados) return
    setSendError(null)
    try {
      await previewMutation({
        materia_id: materiaId,
        alumno_ids: Array.from(selectedStudents),
        mensaje: '',
      })
      setShowPreview(true)
    } catch {
      setSendError('Error al generar la vista previa')
    }
  }

  const handleSend = async () => {
    if (selectedStudents.size === 0 || !atrasados) return
    setSendError(null)
    try {
      await sendMutation({
        materia_id: materiaId,
        alumno_ids: Array.from(selectedStudents),
        mensaje: '',
      })
      setShowPreview(false)
    } catch {
      setSendError('Error al enviar la comunicación')
    }
  }

  const selectedCount = selectedStudents.size
  const hasTrackingData = tracking && tracking.items.length > 0
  const allDone = hasTrackingData
    ? tracking!.items.every(
        (item) => item.estado === 'OK' || item.estado === 'Failed',
      )
    : false

  const timedOut =
    isTracking && tracking && !allDone
      ? tracking.items.length > 0 &&
        tracking.items.some(
          (item) =>
            item.estado === 'Pending' || item.estado === 'Sending',
        )
      : false

  if (!atrasados || atrasados.length === 0) {
    return (
      <Card>
        <CardContent className="py-8 text-center">
          <Badge variant="success" className="mb-2">
            No hay alumnos atrasados
          </Badge>
          <p className="text-sm text-muted-foreground">
            No hay alumnos atrasados para comunicar
          </p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      {/* Student selector */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h3 className="font-medium">Alumnos atrasados</h3>
            <Badge variant="secondary">
              {selectedCount} seleccionados
            </Badge>
          </div>
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={toggleAll}>
              {selectedCount === atrasados.length
                ? 'Deseleccionar todos'
                : 'Seleccionar todos'}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowHistory(!showHistory)}
            >
              <History className="mr-1 h-4 w-4" />
              Historial
            </Button>
          </div>
        </div>

        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-12">
                  <Checkbox
                    checked={
                      atrasados.length > 0 &&
                      selectedCount === atrasados.length
                    }
                    onCheckedChange={toggleAll}
                  />
                </TableHead>
                <TableHead>Legajo</TableHead>
                <TableHead>Nombre</TableHead>
                <TableHead>% Aprobación</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {atrasados.map((alumno: AlumnoAtrasado) => (
                <TableRow key={alumno.legajo}>
                  <TableCell>
                    <Checkbox
                      checked={selectedStudents.has(alumno.legajo)}
                      onCheckedChange={() => toggleStudent(alumno.legajo)}
                    />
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
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </div>

      {/* Preview section */}
      {showPreview && previewData && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Vista previa del mensaje</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="rounded-md bg-muted p-4">
              <p className="text-sm whitespace-pre-wrap">
                {previewData.mensaje}
              </p>
            </div>
            <p className="text-xs text-muted-foreground">
              Destinatarios: {previewData.destinatarios.join(', ')}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Tracking section */}
      {isTracking && hasTrackingData && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Spinner size="sm" />
              Estado del envío
              {allDone && (
                <CheckCircle2 className="h-5 w-5 text-green-500" />
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Alumno</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead>Última actualización</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tracking!.items.map((item, idx) => {
                    const config =
                      STATUS_CONFIG[item.estado] || STATUS_CONFIG.Pending
                    const Icon = config.icon
                    return (
                      <TableRow key={idx}>
                        <TableCell className="font-medium">
                          {item.alumno_nombre}
                        </TableCell>
                        <TableCell>
                          <Badge variant={config.variant}>
                            <Icon
                              className={`mr-1 h-3 w-3 ${item.estado === 'Sending' ? 'animate-spin' : ''}`}
                            />
                            {config.label}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {item.ultima_actualizacion || '—'}
                        </TableCell>
                      </TableRow>
                    )
                  })}
                </TableBody>
              </Table>
            </div>

            {allDone && (
              <div className="flex items-center justify-between">
                <p className="text-sm text-muted-foreground">
                  {
                    tracking!.items.filter((i) => i.estado === 'OK').length
                  }{' '}
                  enviados,{' '}
                  {
                    tracking!.items.filter((i) => i.estado === 'Failed')
                      .length
                  }{' '}
                  fallidos
                </p>
                <Button variant="outline" size="sm" onClick={stopTracking}>
                  Cerrar tracking
                </Button>
              </div>
            )}

            {timedOut && (
              <div className="rounded-md bg-yellow-50 p-3 text-sm text-yellow-800 dark:bg-yellow-950 dark:text-yellow-300">
                Algunos mensajes aún están pendientes. Revisá el estado más
                tarde.
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Error */}
      {sendError && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {sendError}
        </div>
      )}

      {/* Actions */}
      <div className="flex justify-end gap-2">
        <Button
          variant="outline"
          onClick={handlePreview}
          disabled={selectedCount === 0 || isPreviewing}
        >
          {isPreviewing ? (
            <Spinner size="sm" className="mr-2" />
          ) : (
            <Eye className="mr-2 h-4 w-4" />
          )}
          Vista previa
        </Button>
        <Button
          onClick={handleSend}
          disabled={selectedCount === 0 || isSending}
        >
          {isSending ? (
            <Spinner size="sm" className="mr-2" />
          ) : (
            <Send className="mr-2 h-4 w-4" />
          )}
          Enviar comunicación
        </Button>
      </div>
    </div>
  )
}
