import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/shared/components/ui/sheet'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Badge } from '@/shared/components/ui/badge'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Aviso } from '@/features/coordinacion/avisos/types'

const severityVariant: Record<string, 'info' | 'warning' | 'error'> = {
  info: 'info',
  warning: 'warning',
  critical: 'error',
}

interface AvisoDetailDrawerProps {
  aviso: Aviso | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function AvisoDetailDrawer({ aviso, open, onOpenChange }: AvisoDetailDrawerProps) {
  if (!aviso) return null

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[500px] sm:max-w-[500px]">
        <SheetHeader>
          <SheetTitle>{aviso.titulo}</SheetTitle>
          <SheetDescription>
            Detalle completo del aviso
          </SheetDescription>
        </SheetHeader>

        <div className="mt-6 space-y-4">
          <div className="flex items-center gap-2">
            <StatusBadge variant={severityVariant[aviso.severidad] ?? 'default'}>
              {aviso.severidad === 'critical' ? 'Crítica' :
               aviso.severidad === 'warning' ? 'Advertencia' : 'Info'}
            </StatusBadge>
            <StatusBadge variant={aviso.activo ? 'active' : 'inactive'}>
              {aviso.activo ? 'Activo' : 'Inactivo'}
            </StatusBadge>
          </div>

          <div>
            <h4 className="mb-1 text-sm font-medium text-muted-foreground">Alcance</h4>
            <Badge variant="outline">
              {aviso.alcance === 'global' ? 'Global' :
               aviso.alcance === 'materia' ? `Materia: ${aviso.materia_nombre ?? aviso.materia_id}` :
               `Cohorte: ${aviso.cohorte_nombre ?? aviso.cohorte_id}`}
            </Badge>
          </div>

          <div>
            <h4 className="mb-1 text-sm font-medium text-muted-foreground">Cuerpo</h4>
            <p className="whitespace-pre-wrap text-sm">{aviso.cuerpo}</p>
          </div>

          <div>
            <h4 className="mb-1 text-sm font-medium text-muted-foreground">Vigencia</h4>
            <p className="text-sm">
              {aviso.vigencia_desde
                ? format(new Date(aviso.vigencia_desde), 'dd/MM/yyyy', { locale: es })
                : '—'}{' '}
              →{' '}
              {aviso.vigencia_hasta
                ? format(new Date(aviso.vigencia_hasta), 'dd/MM/yyyy', { locale: es })
                : '—'}
            </p>
          </div>

          <div>
            <h4 className="mb-1 text-sm font-medium text-muted-foreground">
              Roles destinatarios
            </h4>
            <div className="flex flex-wrap gap-1">
              {aviso.roles_destinatarios.map((rol) => (
                <Badge key={rol} variant="secondary">
                  {rol}
                </Badge>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div>
              <h4 className="text-sm font-medium text-muted-foreground">
                Requiere ACK
              </h4>
              <p className="text-sm">{aviso.require_ack ? 'Sí' : 'No'}</p>
            </div>
            <div>
              <h4 className="text-sm font-medium text-muted-foreground">Orden</h4>
              <p className="text-sm">{aviso.orden}</p>
            </div>
          </div>

          <div className="text-xs text-muted-foreground">
            <p>Creado: {aviso.created_at ? format(new Date(aviso.created_at), 'dd/MM/yyyy HH:mm', { locale: es }) : '—'}</p>
            <p>Actualizado: {aviso.updated_at ? format(new Date(aviso.updated_at), 'dd/MM/yyyy HH:mm', { locale: es }) : '—'}</p>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  )
}
