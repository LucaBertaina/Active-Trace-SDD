import { get, post, patch, del } from '@/shared/services/api'
import type { Aviso, AvisoFormData, AvisoFilters } from '@/features/coordinacion/avisos/types'

export const avisosService = {
  list: (filters?: AvisoFilters) =>
    get<Aviso[]>('/avisos', filters as Record<string, unknown>),

  getById: (id: string) =>
    get<Aviso>(`/avisos/${id}`),

  create: (data: AvisoFormData) =>
    post<Aviso>('/avisos', data),

  update: (id: string, data: Partial<AvisoFormData>) =>
    patch<Aviso>(`/avisos/${id}`, data),

  delete: (id: string) =>
    del<void>(`/avisos/${id}`),

  toggleActivo: (id: string, activo: boolean) =>
    patch<Aviso>(`/avisos/${id}`, { activo }),

  acknowledge: (id: string) =>
    post<void>(`/avisos/${id}/ack`),
}
