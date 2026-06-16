import apiClient, { get, post, patch } from '@/shared/services/api'
import type {
  Comision,
  AlumnoAtrasado,
  RankingEntry,
  NotaFinal,
  Reporte,
  ActividadPreview,
  ImportConfirmPayload,
  ImportResult,
  Umbral,
  EntregaSinCorregir,
  ComunicacionPreview,
  ComunicacionEnvio,
  TrackingEstado,
  MonitoreoEstudiante,
} from '@/features/academico/types'

// ── Comisiones ──

export async function fetchMisComisiones(): Promise<Comision[]> {
  return get<Comision[]>('/mis-comisiones')
}

// ── Importar calificaciones ──

export async function importarCalificaciones(
  materiaId: string,
  file: File,
): Promise<{ actividades: ActividadPreview[] }> {
  const formData = new FormData()
  formData.append('file', file)
  const response = await apiClient.post<{ actividades: ActividadPreview[] }>(
    `/materias/${materiaId}/calificaciones/importar`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    },
  )
  return response.data
}

export async function confirmarImportacion(
  materiaId: string,
  payload: ImportConfirmPayload,
): Promise<ImportResult> {
  return post<ImportResult>(
    `/materias/${materiaId}/calificaciones/confirmar`,
    payload,
  )
}

// ── Umbral ──

export async function fetchUmbral(materiaId: string): Promise<Umbral> {
  return get<Umbral>(`/materias/${materiaId}/umbral`)
}

export async function actualizarUmbral(
  materiaId: string,
  data: Umbral,
): Promise<Umbral> {
  return patch<Umbral>(`/materias/${materiaId}/umbral`, data)
}

// ── Análisis académico ──

export async function fetchAtrasados(
  materiaId: string,
): Promise<AlumnoAtrasado[]> {
  return get<AlumnoAtrasado[]>(`/materias/${materiaId}/atrasados`)
}

export async function fetchRanking(
  materiaId: string,
): Promise<RankingEntry[]> {
  return get<RankingEntry[]>(`/materias/${materiaId}/ranking`)
}

export async function fetchNotasFinales(
  materiaId: string,
): Promise<NotaFinal[]> {
  return get<NotaFinal[]>(`/materias/${materiaId}/notas-finales`)
}

export async function fetchReportes(materiaId: string): Promise<Reporte> {
  return get<Reporte>(`/materias/${materiaId}/reportes`)
}

// ── Entregas sin corregir ──

export async function importarEntregas(
  materiaId: string,
  file: File,
): Promise<{ message: string }> {
  const formData = new FormData()
  formData.append('file', file)
  const response = await apiClient.post<{ message: string }>(
    `/materias/${materiaId}/entregas-sin-corregir/importar`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    },
  )
  return response.data
}

export async function fetchEntregasSinCorregir(
  materiaId: string,
): Promise<EntregaSinCorregir[]> {
  return get<EntregaSinCorregir[]>(
    `/materias/${materiaId}/entregas-sin-corregir`,
  )
}

export function getExportEntregasUrl(materiaId: string): string {
  return `/api/v1/materias/${materiaId}/entregas-sin-corregir/export`
}

// ── Comunicación ──

export async function previewComunicacion(
  data: ComunicacionEnvio,
): Promise<ComunicacionPreview> {
  return post<ComunicacionPreview>('/comunicaciones/preview', data)
}

export async function enviarComunicacion(
  data: ComunicacionEnvio,
): Promise<{ id: string }> {
  return post<{ id: string }>('/comunicaciones/enviar', data)
}

export async function fetchTracking(
  comunicacionId: string,
): Promise<TrackingEstado> {
  return get<TrackingEstado>(`/comunicaciones/${comunicacionId}/tracking`)
}

// ── Monitoreo ──

export async function fetchMonitoreo(
  materiaId: string,
): Promise<MonitoreoEstudiante[]> {
  return get<MonitoreoEstudiante[]>(`/materias/${materiaId}/monitoreo`)
}
