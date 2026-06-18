import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { usuariosService } from '../services/usuariosService'
import type { UsuarioFormData } from '@/features/admin/types'

const USUARIOS_KEY = 'usuarios'

export function useUsuariosList(filters?: Record<string, unknown>) {
  return useQuery({
    queryKey: [USUARIOS_KEY, 'list', filters],
    queryFn: () => usuariosService.listar(filters),
  })
}

export function useUsuarioDetail(id: string) {
  return useQuery({
    queryKey: [USUARIOS_KEY, id],
    queryFn: () => usuariosService.obtener(id),
    enabled: !!id,
  })
}

export function useCrearUsuario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: UsuarioFormData) => usuariosService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}

export function useActualizarUsuario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<UsuarioFormData> }) =>
      usuariosService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}

export function useDesactivarUsuario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => usuariosService.desactivar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}
