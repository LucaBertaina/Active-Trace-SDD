import { get, post, patch } from '@/shared/services/api'
import type { Tarea, Comentario, TareaFormData, TareaFilters, EstadoTarea } from '@/features/coordinacion/tareas/types'

export const tareasService = {
  misTareas: (filters?: TareaFilters) =>
    get<Tarea[]>('/tareas/mias', filters as Record<string, unknown>),

  listAll: (filters?: TareaFilters) =>
    get<Tarea[]>('/tareas', filters as Record<string, unknown>),

  getById: (id: string) =>
    get<Tarea>(`/tareas/${id}`),

  create: (data: TareaFormData) =>
    post<Tarea>('/tareas', data),

  updateEstado: (id: string, estado: EstadoTarea) =>
    patch<Tarea>(`/tareas/${id}/estado`, { estado }),

  addComentario: (tareaId: string, contenido: string) =>
    post<Comentario>(`/tareas/${tareaId}/comentarios`, { contenido }),

  delegar: (tareaId: string, docente_id: string) =>
    post<Tarea>(`/tareas/${tareaId}/delegar`, { docente_id }),
}
