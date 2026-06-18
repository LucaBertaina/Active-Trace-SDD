import { get, post, patch, del } from '@/shared/services/api'
import type { Cohorte, CohorteFormData } from '@/features/admin/types'

export const cohortesService = {
  listar: (carreraId?: string) =>
    get<Cohorte[]>('/admin/cohortes', carreraId ? { carrera_id: carreraId } : undefined),

  obtener: (id: string) =>
    get<Cohorte>(`/admin/cohortes/${id}`),

  crear: (data: CohorteFormData) =>
    post<Cohorte>('/admin/cohortes', data),

  actualizar: (id: string, data: Partial<CohorteFormData>) =>
    patch<Cohorte>(`/admin/cohortes/${id}`, data),

  desactivar: (id: string) =>
    del<void>(`/admin/cohortes/${id}`),
}
