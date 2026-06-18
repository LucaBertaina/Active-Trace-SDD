import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { carrerasService } from '../services/carrerasService'
import type { CarreraFormData } from '@/features/admin/types'

const CARRERAS_KEY = 'carreras'

export function useCarreras() {
  return useQuery({
    queryKey: [CARRERAS_KEY],
    queryFn: () => carrerasService.listar(),
  })
}

export function useCarrera(id: string) {
  return useQuery({
    queryKey: [CARRERAS_KEY, id],
    queryFn: () => carrerasService.obtener(id),
    enabled: !!id,
  })
}

export function useCrearCarrera() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: CarreraFormData) => carrerasService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [CARRERAS_KEY] })
    },
  })
}

export function useActualizarCarrera() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<CarreraFormData> }) =>
      carrerasService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [CARRERAS_KEY] })
    },
  })
}

export function useDesactivarCarrera() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => carrerasService.desactivar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [CARRERAS_KEY] })
    },
  })
}
