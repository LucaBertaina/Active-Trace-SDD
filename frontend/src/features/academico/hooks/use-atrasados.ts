import { useQuery } from '@tanstack/react-query'
import { fetchAtrasados } from '@/features/academico/services/academico-service'
import type { AlumnoAtrasado } from '@/features/academico/types'

export function useAtrasados(materiaId: string) {
  return useQuery<AlumnoAtrasado[]>({
    queryKey: ['analisis', 'atrasados', materiaId],
    queryFn: () => fetchAtrasados(materiaId),
    staleTime: 30_000,
  })
}
