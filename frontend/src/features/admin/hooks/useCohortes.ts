import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { cohortesService } from '../services/cohortesService'
import type { CohorteFormData } from '@/features/admin/types'

const COHORTES_KEY = 'cohortes'

export function useCohortes(carreraId?: string) {
  return useQuery({
    queryKey: [COHORTES_KEY, carreraId],
    queryFn: () => cohortesService.listar(carreraId),
  })
}

export function useCohorte(id: string) {
  return useQuery({
    queryKey: [COHORTES_KEY, id],
    queryFn: () => cohortesService.obtener(id),
    enabled: !!id,
  })
}

export function useCrearCohorte() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: CohorteFormData) => cohortesService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COHORTES_KEY] })
    },
  })
}

export function useActualizarCohorte() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<CohorteFormData> }) =>
      cohortesService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COHORTES_KEY] })
    },
  })
}

export function useDesactivarCohorte() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => cohortesService.desactivar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COHORTES_KEY] })
    },
  })
}
