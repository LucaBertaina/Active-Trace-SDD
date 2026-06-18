import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { liquidacionesService } from '../services/liquidacionesService'
import type { PaginatedResponse } from '@/shared/types/api'
import type { LiquidacionResponse } from '@/features/finanzas/types'

const LIQUIDACIONES_KEYS = {
  all: ['liquidaciones'] as const,
  preview: (cohorteId: string, periodo: string) =>
    ['liquidaciones', 'preview', cohorteId, periodo] as const,
  list: (filters?: Record<string, unknown>) =>
    ['liquidaciones', 'list', filters] as const,
  detail: (id: string) => ['liquidaciones', id] as const,
}

export function useLiquidacionPreview(cohorteId: string, periodo: string) {
  return useQuery({
    queryKey: LIQUIDACIONES_KEYS.preview(cohorteId, periodo),
    queryFn: () => liquidacionesService.preview(cohorteId, periodo),
    enabled: !!cohorteId && !!periodo,
  })
}

export function useLiquidacionesList(filters?: Record<string, unknown>) {
  return useQuery({
    queryKey: LIQUIDACIONES_KEYS.list(filters),
    queryFn: () => liquidacionesService.listar(filters),
  })
}

export function useLiquidacionDetail(id: string) {
  return useQuery({
    queryKey: LIQUIDACIONES_KEYS.detail(id),
    queryFn: () => liquidacionesService.obtener(id),
    enabled: !!id,
  })
}

export function useCerrarLiquidacion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => liquidacionesService.cerrar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: LIQUIDACIONES_KEYS.all })
    },
  })
}
