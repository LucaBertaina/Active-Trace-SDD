import { get, post, patch, del } from '@/shared/services/api'
import type { Carrera, CarreraFormData } from '@/features/admin/types'

export const carrerasService = {
  listar: () =>
    get<Carrera[]>('/admin/carreras'),

  obtener: (id: string) =>
    get<Carrera>(`/admin/carreras/${id}`),

  crear: (data: CarreraFormData) =>
    post<Carrera>('/admin/carreras', data),

  actualizar: (id: string, data: Partial<CarreraFormData>) =>
    patch<Carrera>(`/admin/carreras/${id}`, data),

  desactivar: (id: string) =>
    del<void>(`/admin/carreras/${id}`),
}
