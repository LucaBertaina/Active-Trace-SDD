import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { facturasService } from '../services/facturasService'
import type { FacturaFormData } from '@/features/finanzas/types'

const FACTURAS_KEYS = {
  all: ['facturas'] as const,
  list: (filters?: Record<string, unknown>) => ['facturas', 'list', filters] as const,
  detail: (id: string) => ['facturas', id] as const,
}

export function useFacturasList(filters?: Record<string, unknown>) {
  return useQuery({
    queryKey: FACTURAS_KEYS.list(filters),
    queryFn: () => facturasService.listar(filters),
  })
}

export function useFacturaDetail(id: string) {
  return useQuery({
    queryKey: FACTURAS_KEYS.detail(id),
    queryFn: () => facturasService.obtener(id),
    enabled: !!id,
  })
}

export function useCrearFactura() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: FacturaFormData) => facturasService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: FACTURAS_KEYS.all })
    },
  })
}

export function useCambiarEstadoFactura() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, estado }: { id: string; estado: string }) =>
      facturasService.cambiarEstado(id, estado),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: FACTURAS_KEYS.all })
    },
  })
}
