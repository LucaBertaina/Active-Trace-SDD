import { useQuery } from '@tanstack/react-query'
import { encuentrosService } from '@/features/coordinacion/encuentros/services/encuentrosService'
import type { EncuentroFilters } from '@/features/coordinacion/encuentros/types'

const ENCUENTROS_KEY = 'encuentros'

export function useEncuentrosAdmin(filters?: EncuentroFilters) {
  return useQuery({
    queryKey: [ENCUENTROS_KEY, filters],
    queryFn: () => encuentrosService.listAdmin(filters),
  })
}
