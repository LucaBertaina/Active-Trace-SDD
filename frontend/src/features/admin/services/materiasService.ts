import { get, post, patch, del } from '@/shared/services/api'
import type { Materia, MateriaFormData } from '@/features/admin/types'

export const materiasService = {
  listar: (estado?: string) =>
    get<Materia[]>('/admin/materias', estado ? { estado } : undefined),

  obtener: (id: string) =>
    get<Materia>(`/admin/materias/${id}`),

  crear: (data: MateriaFormData) =>
    post<Materia>('/admin/materias', data),

  actualizar: (id: string, data: Partial<MateriaFormData>) =>
    patch<Materia>(`/admin/materias/${id}`, data),

  desactivar: (id: string) =>
    del<void>(`/admin/materias/${id}`),
}
