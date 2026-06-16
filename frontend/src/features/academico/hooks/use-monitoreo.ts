import { useQuery } from '@tanstack/react-query'
import { fetchMonitoreo } from '@/features/academico/services/academico-service'
import type { MonitoreoEstudiante } from '@/features/academico/types'

export function useMonitoreo(materiaId: string) {
  return useQuery<MonitoreoEstudiante[]>({
    queryKey: ['monitoreo', materiaId],
    queryFn: () => fetchMonitoreo(materiaId),
    refetchInterval: 30_000,
  })
}
