import { get } from '@/shared/services/api'
import type {
  AccionesPorDia,
  EstadoComunicacion,
  Interaccion,
  UltimasAccionesEntry,
  AuditoriaFilters,
} from '@/features/admin/types'

export const auditoriaService = {
  accionesPorDia: (filters?: AuditoriaFilters) =>
    get<AccionesPorDia[]>('/auditoria/acciones-por-dia', filters as Record<string, unknown>),

  estadoComunicaciones: (filters?: AuditoriaFilters) =>
    get<EstadoComunicacion[]>('/auditoria/estado-comunicaciones', filters as Record<string, unknown>),

  interacciones: (filters?: AuditoriaFilters) =>
    get<Interaccion[]>('/auditoria/interacciones', filters as Record<string, unknown>),

  ultimasAcciones: async (filters?: AuditoriaFilters) => {
    const response = await get<{ items: UltimasAccionesEntry[]; total: number; limit: number }>(
      '/auditoria/ultimas-acciones',
      { limit: 10, ...filters } as Record<string, unknown>,
    )
    return response.items
  },
}
