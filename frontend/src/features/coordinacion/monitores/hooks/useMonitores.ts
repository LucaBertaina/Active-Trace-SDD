import { useQuery, useMutation } from '@tanstack/react-query'
import { monitoresService } from '@/features/coordinacion/monitores/services/monitoresService'
import type { MonitorFilters } from '@/features/coordinacion/monitores/types'

const MONITOR_KEY = 'monitor'

export function useMonitores(filters?: MonitorFilters) {
  return useQuery({
    queryKey: [MONITOR_KEY, filters],
    queryFn: () => monitoresService.listAlumnos(filters),
  })
}

export function useExportarMonitores() {
  return useMutation({
    mutationFn: (filters?: MonitorFilters) => monitoresService.exportar(filters),
    onSuccess: (blob) => {
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'monitor-alumnos.xlsx'
      a.click()
      window.URL.revokeObjectURL(url)
    },
  })
}
