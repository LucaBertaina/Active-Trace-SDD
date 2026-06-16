import { get, post, patch, del } from '@/shared/services/api'
import type {
  EquipoAsignacion,
  UsuarioDocente,
  AsignacionRequest,
  AsignacionMasivaRequest,
  ClonarRequest,
  VigenciaUpdate,
  EquipoFilters,
} from '@/features/coordinacion/equipos/types'

export const equiposService = {
  // Mis equipos
  misEquipos: (filters?: EquipoFilters) =>
    get<EquipoAsignacion[]>('/equipos/mis-equipos', filters as Record<string, unknown>),

  // Usuarios docentes (admin)
  listUsuarios: (filters?: { activo?: boolean; rol?: string; busqueda?: string }) =>
    get<UsuarioDocente[]>('/usuarios/equipo-docente', filters as Record<string, unknown>),

  createUsuario: (data: Partial<UsuarioDocente>) =>
    post<UsuarioDocente>('/usuarios/equipo-docente', data),

  updateUsuario: (id: string, data: Partial<UsuarioDocente>) =>
    patch<UsuarioDocente>(`/usuarios/equipo-docente/${id}`, data),

  toggleUsuarioActivo: (id: string, activo: boolean) =>
    patch<UsuarioDocente>(`/usuarios/equipo-docente/${id}`, { activo }),

  // Asignaciones
  listAsignaciones: (filters?: EquipoFilters) =>
    get<EquipoAsignacion[]>('/equipos', filters as Record<string, unknown>),

  asignar: (data: AsignacionRequest) =>
    post<EquipoAsignacion>('/equipos/asignar', data),

  asignarMasiva: (data: AsignacionMasivaRequest) =>
    post<{ cantidad: number; conflictos?: string[] }>('/equipos/asignar-masiva', data),

  clonar: (data: ClonarRequest) =>
    post<{ cantidad: number }>('/equipos/clonar', data),

  actualizarVigencia: (id: string, data: VigenciaUpdate) =>
    patch<EquipoAsignacion>(`/equipos/${id}/vigencia`, data),

  eliminarAsignacion: (id: string) =>
    del<void>(`/equipos/${id}`),

  exportar: async (filters?: EquipoFilters): Promise<Blob> => {
    const { default: apiClient } = await import('@/shared/services/api')
    const response = await apiClient.get('/equipos/exportar', {
      params: filters as Record<string, unknown>,
      responseType: 'blob',
    })
    return response.data
  },
}
