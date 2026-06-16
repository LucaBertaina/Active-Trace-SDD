import { post } from '@/shared/services/api'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'

export const setupService = {
  createCohorte: async (data: SetupState['cohorte']) => {
    return post('/estructura/cohortes', data)
  },

  clonarEquipo: async (data: SetupState['clonar']) => {
    return post('/equipos/clonar', data)
  },

  uploadPrograma: async (materiaId: string, file: File, cohorteId: string) => {
    const { default: apiClient } = await import('@/shared/services/api')
    const formData = new FormData()
    formData.append('file', file)
    formData.append('materia_id', materiaId)
    formData.append('cohorte_id', cohorteId)
    return apiClient.post('/estructura/programas', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  saveEvaluaciones: async (data: SetupState['fechasEvaluacion']) => {
    return post('/estructura/evaluaciones', { fechas: data })
  },

  publishAviso: async (data: SetupState['aviso']) => {
    return post('/avisos', data)
  },
}
