import { get, post, patch, del } from '@/shared/services/api'
import type { SalarioBase, SalarioBaseFormData, SalarioPlus, SalarioPlusFormData } from '@/features/finanzas/types'

export const salariosService = {
  // ── Base ──
  listarBase: () =>
    get<SalarioBase[]>('/salarios/base'),

  crearBase: (data: SalarioBaseFormData) =>
    post<SalarioBase>('/salarios/base', data),

  actualizarBase: (id: string, data: Partial<SalarioBaseFormData>) =>
    patch<SalarioBase>(`/salarios/base/${id}`, data),

  eliminarBase: (id: string) =>
    del<void>(`/salarios/base/${id}`),

  // ── Plus ──
  listarPlus: () =>
    get<SalarioPlus[]>('/salarios/plus'),

  crearPlus: (data: SalarioPlusFormData) =>
    post<SalarioPlus>('/salarios/plus', data),

  actualizarPlus: (id: string, data: Partial<SalarioPlusFormData>) =>
    patch<SalarioPlus>(`/salarios/plus/${id}`, data),

  eliminarPlus: (id: string) =>
    del<void>(`/salarios/plus/${id}`),
}
