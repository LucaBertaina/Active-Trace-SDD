import { get, post, patch, del } from '@/shared/services/api'
import type { Usuario, UsuarioFormData } from '@/features/admin/types'

export const usuariosService = {
  listar: (filters?: Record<string, unknown>) =>
    get<Usuario[]>('/admin/usuarios/', filters),

  obtener: (id: string) =>
    get<Usuario>(`/admin/usuarios/${id}`),

  crear: (data: UsuarioFormData) =>
    post<Usuario>('/admin/usuarios/', data),

  actualizar: (id: string, data: Partial<UsuarioFormData>) =>
    patch<Usuario>(`/admin/usuarios/${id}`, data),

  desactivar: (id: string) =>
    del<void>(`/admin/usuarios/${id}`),
}
