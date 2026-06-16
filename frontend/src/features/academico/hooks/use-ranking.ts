import { useQuery } from '@tanstack/react-query'
import { fetchRanking } from '@/features/academico/services/academico-service'
import type { RankingEntry } from '@/features/academico/types'

export function useRanking(materiaId: string) {
  return useQuery<RankingEntry[]>({
    queryKey: ['analisis', 'ranking', materiaId],
    queryFn: () => fetchRanking(materiaId),
    staleTime: 30_000,
  })
}
