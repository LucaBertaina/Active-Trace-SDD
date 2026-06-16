import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { equiposService } from '@/features/coordinacion/equipos/services/equiposService'
import type { UsuarioDocente } from '@/features/coordinacion/equipos/types'

const USUARIOS_KEY = 'usuarios-docentes'

export function useUsuariosDocentes(filters?: {
  activo?: boolean
  rol?: string
  busqueda?: string
}) {
  return useQuery({
    queryKey: [USUARIOS_KEY, filters],
    queryFn: () => equiposService.listUsuarios(filters),
  })
}

export function useCreateUsuario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: Partial<UsuarioDocente>) => equiposService.createUsuario(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}

export function useUpdateUsuario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<UsuarioDocente> }) =>
      equiposService.updateUsuario(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}

export function useToggleUsuarioActivo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, activo }: { id: string; activo: boolean }) =>
      equiposService.toggleUsuarioActivo(id, activo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [USUARIOS_KEY] })
    },
  })
}
