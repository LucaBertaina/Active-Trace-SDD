import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { coloquiosService } from '@/features/coordinacion/coloquios/services/coloquiosService'
import type { ColoquioFormData } from '@/features/coordinacion/coloquios/types'

const COLOQUIOS_KEY = 'coloquios'

export function useMetricasColoquios() {
  return useQuery({
    queryKey: [COLOQUIOS_KEY, 'metricas'],
    queryFn: () => coloquiosService.metricas(),
  })
}

export function useConvocatorias(filters?: { materia?: string; estado?: string }) {
  return useQuery({
    queryKey: [COLOQUIOS_KEY, 'convocatorias', filters],
    queryFn: () => coloquiosService.list(filters),
  })
}

export function useConvocatoria(id: string) {
  return useQuery({
    queryKey: [COLOQUIOS_KEY, id],
    queryFn: () => coloquiosService.getById(id),
    enabled: !!id,
  })
}

export function useCreateConvocatoria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ColoquioFormData) => coloquiosService.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COLOQUIOS_KEY] })
    },
  })
}

export function useUpdateConvocatoria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ColoquioFormData> }) =>
      coloquiosService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COLOQUIOS_KEY] })
    },
  })
}

export function useDeleteConvocatoria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => coloquiosService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COLOQUIOS_KEY] })
    },
  })
}

export function useImportarAlumnos() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, file }: { id: string; file: File }) =>
      coloquiosService.importarAlumnos(id, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [COLOQUIOS_KEY] })
    },
  })
}

export function useAgendaColoquios() {
  return useQuery({
    queryKey: [COLOQUIOS_KEY, 'agenda'],
    queryFn: () => coloquiosService.agenda(),
  })
}
