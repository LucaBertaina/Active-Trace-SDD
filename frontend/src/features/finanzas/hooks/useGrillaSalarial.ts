import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { salariosService } from '../services/salariosService'
import type { SalarioBaseFormData, SalarioPlusFormData } from '@/features/finanzas/types'

const GRILLA_KEYS = {
  all: ['salarios'] as const,
  base: ['salarios', 'base'] as const,
  plus: ['salarios', 'plus'] as const,
}

// ── Salarios Base ──

export function useSalariosBase() {
  return useQuery({
    queryKey: GRILLA_KEYS.base,
    queryFn: () => salariosService.listarBase(),
  })
}

export function useCrearSalarioBase() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: SalarioBaseFormData) => salariosService.crearBase(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.base })
    },
  })
}

export function useActualizarSalarioBase() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<SalarioBaseFormData> }) =>
      salariosService.actualizarBase(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.base })
    },
  })
}

export function useEliminarSalarioBase() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => salariosService.eliminarBase(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.base })
    },
  })
}

// ── Salarios Plus ──

export function useSalariosPlus() {
  return useQuery({
    queryKey: GRILLA_KEYS.plus,
    queryFn: () => salariosService.listarPlus(),
  })
}

export function useCrearSalarioPlus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: SalarioPlusFormData) => salariosService.crearPlus(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.plus })
    },
  })
}

export function useActualizarSalarioPlus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<SalarioPlusFormData> }) =>
      salariosService.actualizarPlus(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.plus })
    },
  })
}

export function useEliminarSalarioPlus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => salariosService.eliminarPlus(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: GRILLA_KEYS.plus })
    },
  })
}
