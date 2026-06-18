import { get, post } from '@/shared/services/api'
import type {
  LiquidacionPreviewResponse,
  LiquidacionResponse,
} from '@/features/finanzas/types'
import type { PaginatedResponse } from '@/shared/types/api'

export const liquidacionesService = {
  preview: (cohorteId: string, periodo: string) =>
    get<LiquidacionPreviewResponse>('/liquidaciones/preview', {
      cohorte_id: cohorteId,
      periodo,
    }),

  listar: (filters?: Record<string, unknown>) =>
    get<PaginatedResponse<LiquidacionResponse>>('/liquidaciones/', filters),

  obtener: (id: string) =>
    get<LiquidacionResponse>(`/liquidaciones/${id}`),

  cerrar: (id: string) =>
    post<{ mensaje: string }>(`/liquidaciones/${id}/cerrar`),
}
