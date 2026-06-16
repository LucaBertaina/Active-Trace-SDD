import { get } from '@/shared/services/api'
import type { Encuentro, EncuentroFilters } from '@/features/coordinacion/encuentros/types'

export const encuentrosService = {
  listAdmin: (filters?: EncuentroFilters) =>
    get<Encuentro[]>('/encuentros', filters as Record<string, unknown>),
}
