import { get, post, patch, del } from '@/shared/services/api'
import type {
  Convocatoria,
  MetricasColoquios,
  ColoquioFormData,
} from '@/features/coordinacion/coloquios/types'

export const coloquiosService = {
  metricas: () =>
    get<MetricasColoquios>('/coloquios/metricas'),

  list: (filters?: { materia?: string; estado?: string }) =>
    get<Convocatoria[]>('/coloquios', filters as Record<string, unknown>),

  getById: (id: string) =>
    get<Convocatoria>(`/coloquios/${id}`),

  create: (data: ColoquioFormData) =>
    post<Convocatoria>('/coloquios', data),

  update: (id: string, data: Partial<ColoquioFormData>) =>
    patch<Convocatoria>(`/coloquios/${id}`, data),

  delete: (id: string) =>
    del<void>(`/coloquios/${id}`),

  importarAlumnos: async (id: string, file: File): Promise<{ cantidad: number }> => {
    const { default: apiClient } = await import('@/shared/services/api')
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post<{ cantidad: number }>(
      `/coloquios/${id}/importar-alumnos`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
      },
    )
    return response.data
  },

  agenda: () =>
    get<import('@/shared/types/coordinacion').Reserva[]>('/coloquios/agenda'),
}
