import { get } from '@/shared/services/api'
import type { AlumnoEstado, MonitorFilters } from '@/features/coordinacion/monitores/types'

export const monitoresService = {
  listAlumnos: (filters?: MonitorFilters) =>
    get<AlumnoEstado[]>('/monitor/alumnos', filters as Record<string, unknown>),

  exportar: async (filters?: MonitorFilters): Promise<Blob> => {
    const { default: apiClient } = await import('@/shared/services/api')
    const response = await apiClient.get('/monitor/exportar', {
      params: filters as Record<string, unknown>,
      responseType: 'blob',
    })
    return response.data
  },
}
