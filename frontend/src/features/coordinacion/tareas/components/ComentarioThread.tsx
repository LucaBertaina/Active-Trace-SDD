import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Textarea } from '@/shared/components/ui/textarea'
import { Avatar, AvatarFallback } from '@/shared/components/ui/avatar'
import { Send, Loader2 } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import type { Comentario } from '@/features/coordinacion/tareas/types'

interface ComentarioThreadProps {
  comentarios: Comentario[]
  onAddComentario: (contenido: string) => Promise<void>
  isSubmitting?: boolean
}

export function ComentarioThread({
  comentarios,
  onAddComentario,
  isSubmitting,
}: ComentarioThreadProps) {
  const [nuevoComentario, setNuevoComentario] = useState('')

  const handleSubmit = async () => {
    if (!nuevoComentario.trim()) return
    await onAddComentario(nuevoComentario.trim())
    setNuevoComentario('')
  }

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium">Comentarios</h4>

      <div className="max-h-64 space-y-3 overflow-y-auto">
        {comentarios.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sin comentarios aún</p>
        ) : (
          comentarios.map((comentario) => (
            <div key={comentario.id} className="flex gap-3">
              <Avatar className="h-8 w-8">
                <AvatarFallback className="text-xs">
                  {comentario.usuario_nombre
                    .split(' ')
                    .map((n) => n[0])
                    .join('')
                    .slice(0, 2)
                    .toUpperCase()}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">
                    {comentario.usuario_nombre}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {comentario.created_at
                      ? format(new Date(comentario.created_at), 'dd/MM HH:mm', {
                          locale: es,
                        })
                      : '—'}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground">
                  {comentario.contenido}
                </p>
              </div>
            </div>
          ))
        )}
      </div>

      <div className="flex gap-2">
        <Textarea
          placeholder="Escribí un comentario..."
          value={nuevoComentario}
          onChange={(e) => setNuevoComentario(e.target.value)}
          className="min-h-[60px]"
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              handleSubmit()
            }
          }}
        />
        <Button
          size="icon"
          onClick={handleSubmit}
          disabled={!nuevoComentario.trim() || isSubmitting}
        >
          {isSubmitting ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Send className="h-4 w-4" />
          )}
        </Button>
      </div>
    </div>
  )
}
