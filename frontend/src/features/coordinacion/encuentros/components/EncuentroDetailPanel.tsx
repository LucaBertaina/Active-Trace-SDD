import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/shared/components/ui/sheet'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Button } from '@/shared/components/ui/button'
import { ExternalLink, Video } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Encuentro } from '@/features/coordinacion/encuentros/types'

interface EncuentroDetailPanelProps {
  encuentro: Encuentro | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function EncuentroDetailPanel({
  encuentro,
  open,
  onOpenChange,
}: EncuentroDetailPanelProps) {
  if (!encuentro) return null

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[500px] sm:max-w-[500px]">
        <SheetHeader>
          <SheetTitle>{encuentro.titulo}</SheetTitle>
          <SheetDescription>Detalle completo del encuentro</SheetDescription>
        </SheetHeader>

        <div className="mt-6 space-y-4">
          <div className="flex items-center gap-2">
            <StatusBadge
              variant={
                encuentro.estado === 'completado'
                  ? 'success'
                  : encuentro.estado === 'pendiente'
                    ? 'pending'
                    : 'default'
              }
            >
              {encuentro.estado}
            </StatusBadge>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <h4 className="text-xs text-muted-foreground">Materia</h4>
              <p className="text-sm font-medium">{encuentro.materia_nombre}</p>
            </div>
            <div>
              <h4 className="text-xs text-muted-foreground">Docente</h4>
              <p className="text-sm">{encuentro.docente_nombre}</p>
            </div>
            <div>
              <h4 className="text-xs text-muted-foreground">Fecha</h4>
              <p className="text-sm">
                {encuentro.fecha
                  ? format(new Date(encuentro.fecha), 'dd/MM/yyyy', { locale: es })
                  : '—'}
              </p>
            </div>
            <div>
              <h4 className="text-xs text-muted-foreground">Horario</h4>
              <p className="text-sm">{encuentro.horario ?? '—'}</p>
            </div>
          </div>

          {encuentro.enlace_videoconferencia && (
            <div>
              <h4 className="text-xs text-muted-foreground">Enlace videoconferencia</h4>
              <Button
                variant="outline"
                size="sm"
                className="mt-1"
                onClick={() =>
                  window.open(encuentro.enlace_videoconferencia, '_blank')
                }
              >
                <Video className="mr-2 h-4 w-4" />
                Unirse
                <ExternalLink className="ml-2 h-3 w-3" />
              </Button>
            </div>
          )}

          {encuentro.grabacion_url && (
            <div>
              <h4 className="text-xs text-muted-foreground">Grabación</h4>
              <Button
                variant="outline"
                size="sm"
                className="mt-1"
                onClick={() => window.open(encuentro.grabacion_url, '_blank')}
              >
                <ExternalLink className="mr-2 h-4 w-4" />
                Ver grabación
              </Button>
            </div>
          )}

          {encuentro.comentario_interno && (
            <div>
              <h4 className="text-xs text-muted-foreground">Comentario interno</h4>
              <p className="text-sm text-muted-foreground">
                {encuentro.comentario_interno}
              </p>
            </div>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}
