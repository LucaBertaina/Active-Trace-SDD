import { useQuery } from '@tanstack/react-query'
import { fetchReportes } from '@/features/academico/services/academico-service'
import type { Reporte } from '@/features/academico/types'

export function useReportes(materiaId: string) {
  return useQuery<Reporte>({
    queryKey: ['analisis', 'reportes', materiaId],
    queryFn: () => fetchReportes(materiaId),
    staleTime: 30_000,
  })
}
