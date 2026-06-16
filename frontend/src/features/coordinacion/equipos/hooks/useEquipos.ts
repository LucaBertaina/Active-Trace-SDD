import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { equiposService } from '@/features/coordinacion/equipos/services/equiposService'
import type {
  AsignacionRequest,
  AsignacionMasivaRequest,
  ClonarRequest,
  VigenciaUpdate,
  EquipoFilters,
} from '@/features/coordinacion/equipos/types'

const EQUIPOS_KEY = 'equipos'
const ASIGNACIONES_KEY = 'asignaciones'

export function useMisEquipos(filters?: EquipoFilters) {
  return useQuery({
    queryKey: [EQUIPOS_KEY, 'mis-equipos', filters],
    queryFn: () => equiposService.misEquipos(filters),
  })
}

export function useAsignaciones(filters?: EquipoFilters) {
  return useQuery({
    queryKey: [ASIGNACIONES_KEY, filters],
    queryFn: () => equiposService.listAsignaciones(filters),
  })
}

export function useAsignarDocente() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: AsignacionRequest) => equiposService.asignar(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ASIGNACIONES_KEY] })
      queryClient.invalidateQueries({ queryKey: [EQUIPOS_KEY] })
    },
  })
}

export function useAsignarMasiva() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: AsignacionMasivaRequest) => equiposService.asignarMasiva(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ASIGNACIONES_KEY] })
    },
  })
}

export function useClonarEquipo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ClonarRequest) => equiposService.clonar(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ASIGNACIONES_KEY] })
    },
  })
}

export function useActualizarVigencia() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: VigenciaUpdate }) =>
      equiposService.actualizarVigencia(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ASIGNACIONES_KEY] })
      queryClient.invalidateQueries({ queryKey: [EQUIPOS_KEY] })
    },
  })
}

export function useEliminarAsignacion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => equiposService.eliminarAsignacion(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ASIGNACIONES_KEY] })
    },
  })
}

export function useExportarEquipos() {
  return useMutation({
    mutationFn: (filters?: EquipoFilters) => equiposService.exportar(filters),
    onSuccess: (blob) => {
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'equipos-docentes.xlsx'
      a.click()
      window.URL.revokeObjectURL(url)
    },
  })
}
