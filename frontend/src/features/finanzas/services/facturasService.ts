import { get, post, patch } from '@/shared/services/api'
import type { Factura, FacturaFormData } from '@/features/finanzas/types'
import type { PaginatedResponse } from '@/shared/types/api'

export const facturasService = {
  listar: (filters?: Record<string, unknown>) =>
    get<PaginatedResponse<Factura>>('/facturas/', filters),

  obtener: (id: string) =>
    get<Factura>(`/facturas/${id}`),

  crear: (data: FacturaFormData) =>
    post<Factura>('/facturas/', data),

  cambiarEstado: (id: string, estado: string) =>
    patch<{ mensaje: string }>(`/facturas/${id}/estado`, { estado }),
}
