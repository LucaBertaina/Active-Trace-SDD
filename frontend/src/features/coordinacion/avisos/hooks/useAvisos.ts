import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { avisosService } from '@/features/coordinacion/avisos/services/avisosService'
import type { AvisoFormData, AvisoFilters } from '@/features/coordinacion/avisos/types'

const AVISOS_KEY = 'avisos'

export function useAvisos(filters?: AvisoFilters) {
  return useQuery({
    queryKey: [AVISOS_KEY, filters],
    queryFn: () => avisosService.list(filters),
  })
}

export function useAviso(id: string) {
  return useQuery({
    queryKey: [AVISOS_KEY, id],
    queryFn: () => avisosService.getById(id),
    enabled: !!id,
  })
}

export function useCreateAviso() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: AvisoFormData) => avisosService.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [AVISOS_KEY] })
    },
  })
}

export function useUpdateAviso() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<AvisoFormData> }) =>
      avisosService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [AVISOS_KEY] })
    },
  })
}

export function useDeleteAviso() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => avisosService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [AVISOS_KEY] })
    },
  })
}

export function useToggleAvisoActivo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, activo }: { id: string; activo: boolean }) =>
      avisosService.toggleActivo(id, activo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [AVISOS_KEY] })
    },
  })
}

export function useAcknowledgeAviso() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => avisosService.acknowledge(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [AVISOS_KEY] })
    },
  })
}
