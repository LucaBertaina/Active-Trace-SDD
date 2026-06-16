import { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/shared/components/ui/dialog'
import { Button } from '@/shared/components/ui/button'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { ComentarioThread } from './ComentarioThread'
import { Loader2, UserCog } from 'lucide-react'
import type { Tarea, EstadoTarea } from '@/features/coordinacion/tareas/types'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'

const estadoVariant: Record<string, 'pending' | 'active' | 'success' | 'default'> = {
  Abierta: 'pending',
  En_progreso: 'active',
  Completada: 'success',
  Cancelada: 'default',
}

interface TareaDetailModalProps {
  tarea: Tarea | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onUpdateEstado: (estado: EstadoTarea) => Promise<void>
  onAddComentario: (contenido: string) => Promise<void>
  onDelegate: () => void
  isUpdatingEstado?: boolean
  isAddingComentario?: boolean
}

export function TareaDetailModal({
  tarea,
  open,
  onOpenChange,
  onUpdateEstado,
  onAddComentario,
  onDelegate,
  isUpdatingEstado,
  isAddingComentario,
}: TareaDetailModalProps) {
  const [selectedEstado, setSelectedEstado] = useState<EstadoTarea | ''>('')

  if (!tarea) return null

  const handleEstadoChange = async (estado: EstadoTarea) => {
    setSelectedEstado(estado)
    await onUpdateEstado(estado)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{tarea.titulo}</DialogTitle>
          <DialogDescription>
            Detalle y seguimiento de la tarea
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Info */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-muted-foreground">Estado</p>
              <StatusBadge variant={estadoVariant[tarea.estado] ?? 'default'}>
                {tarea.estado === 'En_progreso' ? 'En Progreso' : tarea.estado}
              </StatusBadge>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Docente asignado</p>
              <p className="text-sm font-medium">{tarea.docente_asignado_nombre}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Asignador</p>
              <p className="text-sm">{tarea.asignador_nombre}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Materia</p>
              <p className="text-sm">{tarea.materia_nombre ?? 'General'}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Creada</p>
              <p className="text-sm">
                {tarea.created_at
                  ? format(new Date(tarea.created_at), 'dd/MM/yyyy', { locale: es })
                  : '—'}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Días transcurridos</p>
              <p className="text-sm">{tarea.dias_transcurridos ?? '—'} días</p>
            </div>
          </div>

          {/* Descripción */}
          <div>
            <p className="text-xs text-muted-foreground">Descripción</p>
            <p className="text-sm">{tarea.descripcion}</p>
          </div>

          {/* Criterio de cierre */}
          {tarea.criterio_cierre && (
            <div>
              <p className="text-xs text-muted-foreground">Criterio de cierre</p>
              <p className="text-sm">{tarea.criterio_cierre}</p>
            </div>
          )}

          {/* Acciones */}
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">Cambiar estado:</span>
              <Select
                value={selectedEstado || tarea.estado}
                onValueChange={(v) => handleEstadoChange(v as EstadoTarea)}
              >
                <SelectTrigger className="w-[160px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Abierta">Abierta</SelectItem>
                  <SelectItem value="En_progreso">En Progreso</SelectItem>
                  <SelectItem value="Completada">Completada</SelectItem>
                  <SelectItem value="Cancelada">Cancelada</SelectItem>
                </SelectContent>
              </Select>
              {isUpdatingEstado && <Loader2 className="h-4 w-4 animate-spin" />}
            </div>
            <Button variant="outline" size="sm" onClick={onDelegate}>
              <UserCog className="mr-1 h-4 w-4" />
              Delegar
            </Button>
          </div>

          {/* Comentarios */}
          <ComentarioThread
            comentarios={tarea.comentarios ?? []}
            onAddComentario={onAddComentario}
            isSubmitting={isAddingComentario}
          />
        </div>
      </DialogContent>
    </Dialog>
  )
}
