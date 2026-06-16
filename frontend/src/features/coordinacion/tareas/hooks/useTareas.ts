import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { tareasService } from '@/features/coordinacion/tareas/services/tareasService'
import type { TareaFormData, TareaFilters, EstadoTarea } from '@/features/coordinacion/tareas/types'

const TAREAS_KEY = 'tareas'

export function useMisTareas(filters?: TareaFilters) {
  return useQuery({
    queryKey: [TAREAS_KEY, 'mias', filters],
    queryFn: () => tareasService.misTareas(filters),
  })
}

export function useTareasAdmin(filters?: TareaFilters) {
  return useQuery({
    queryKey: [TAREAS_KEY, 'admin', filters],
    queryFn: () => tareasService.listAll(filters),
  })
}

export function useTarea(id: string) {
  return useQuery({
    queryKey: [TAREAS_KEY, id],
    queryFn: () => tareasService.getById(id),
    enabled: !!id,
  })
}

export function useCreateTarea() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: TareaFormData) => tareasService.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [TAREAS_KEY] })
    },
  })
}

export function useUpdateEstadoTarea() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, estado }: { id: string; estado: EstadoTarea }) =>
      tareasService.updateEstado(id, estado),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [TAREAS_KEY] })
    },
  })
}

export function useAddComentario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ tareaId, contenido }: { tareaId: string; contenido: string }) =>
      tareasService.addComentario(tareaId, contenido),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [TAREAS_KEY] })
    },
  })
}

export function useDelegarTarea() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ tareaId, docente_id }: { tareaId: string; docente_id: string }) =>
      tareasService.delegar(tareaId, docente_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [TAREAS_KEY] })
    },
  })
}
