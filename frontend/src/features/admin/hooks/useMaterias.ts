import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { materiasService } from '../services/materiasService'
import type { MateriaFormData } from '@/features/admin/types'

const MATERIAS_KEY = 'materias'

export function useMaterias(estado?: string) {
  return useQuery({
    queryKey: [MATERIAS_KEY, estado],
    queryFn: () => materiasService.listar(estado),
  })
}

export function useMateria(id: string) {
  return useQuery({
    queryKey: [MATERIAS_KEY, id],
    queryFn: () => materiasService.obtener(id),
    enabled: !!id,
  })
}

export function useCrearMateria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: MateriaFormData) => materiasService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [MATERIAS_KEY] })
    },
  })
}

export function useActualizarMateria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<MateriaFormData> }) =>
      materiasService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [MATERIAS_KEY] })
    },
  })
}

export function useDesactivarMateria() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => materiasService.desactivar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [MATERIAS_KEY] })
    },
  })
}
