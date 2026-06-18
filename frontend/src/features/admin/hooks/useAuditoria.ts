import { useQuery } from '@tanstack/react-query'
import { auditoriaService } from '../services/auditoriaService'
import type { AuditoriaFilters } from '@/features/admin/types'

const AUDITORIA_KEYS = {
  accionesPorDia: (filters?: AuditoriaFilters) => ['auditoria', 'acciones-por-dia', filters] as const,
  estadoComunicaciones: (filters?: AuditoriaFilters) => ['auditoria', 'estado-comunicaciones', filters] as const,
  interacciones: (filters?: AuditoriaFilters) => ['auditoria', 'interacciones', filters] as const,
  ultimasAcciones: (filters?: AuditoriaFilters) => ['auditoria', 'ultimas-acciones', filters] as const,
}

export function useAccionesPorDia(filters?: AuditoriaFilters) {
  return useQuery({
    queryKey: AUDITORIA_KEYS.accionesPorDia(filters),
    queryFn: () => auditoriaService.accionesPorDia(filters),
  })
}

export function useEstadoComunicaciones(filters?: AuditoriaFilters) {
  return useQuery({
    queryKey: AUDITORIA_KEYS.estadoComunicaciones(filters),
    queryFn: () => auditoriaService.estadoComunicaciones(filters),
  })
}

export function useInteracciones(filters?: AuditoriaFilters) {
  return useQuery({
    queryKey: AUDITORIA_KEYS.interacciones(filters),
    queryFn: () => auditoriaService.interacciones(filters),
  })
}

export function useUltimasAcciones(filters?: AuditoriaFilters) {
  return useQuery({
    queryKey: AUDITORIA_KEYS.ultimasAcciones(filters),
    queryFn: () => auditoriaService.ultimasAcciones(filters),
  })
}
