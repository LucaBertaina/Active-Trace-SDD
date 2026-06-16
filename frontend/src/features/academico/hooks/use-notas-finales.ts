import { useQuery } from '@tanstack/react-query'
import { fetchNotasFinales } from '@/features/academico/services/academico-service'
import type { NotaFinal } from '@/features/academico/types'

export function useNotasFinales(materiaId: string) {
  return useQuery<NotaFinal[]>({
    queryKey: ['analisis', 'notas-finales', materiaId],
    queryFn: () => fetchNotasFinales(materiaId),
    staleTime: 30_000,
  })
}
