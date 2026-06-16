export interface Comision {
  materia_id: string
  materia_nombre: string
  cohorte: string
  cantidad_alumnos: number
  actividades_aprobadas: number
  total_actividades: number
  rol: string
  estado: string
}

export interface AlumnoAtrasado {
  legajo: string
  nombre: string
  apellido: string
  porcentaje_aprobacion: number
  actividades_faltantes: ActividadFaltante[]
  ultima_actividad: string | null
}

export interface ActividadFaltante {
  nombre: string
  nota: number | null
  fecha: string | null
  estado: 'aprobado' | 'desaprobado' | 'pendiente'
}

export interface RankingEntry {
  posicion: number
  legajo: string
  nombre: string
  apellido: string
  actividades_aprobadas: number
  total_actividades: number
  porcentaje: number
}

export interface NotaFinal {
  legajo: string
  nombre: string
  apellido: string
  nota_final: number
  estado: 'Aprobado' | 'Desaprobado'
}

export interface Reporte {
  total_alumnos: number
  porcentaje_aprobados: number
  porcentaje_desaprobados: number
  total_actividades: number
  distribucion_notas: DistribucionNota[]
  proporcion_aprobados: ProporcionEstado
}

export interface DistribucionNota {
  rango: string
  cantidad: number
}

export interface ProporcionEstado {
  aprobados: number
  desaprobados: number
}

export interface ActividadPreview {
  id: string
  nombre: string
  fecha: string
  cantidad_calificaciones: number
}

export interface ImportConfirmPayload {
  actividad_ids: string[]
}

export interface ImportResult {
  actividades_importadas: number
  calificaciones_importadas: number
  actividades: ActividadPreview[]
}

export interface Umbral {
  porcentaje: number
}

export interface EntregaSinCorregir {
  alumno_legajo: string
  alumno_nombre: string
  actividad_nombre: string
  fecha_entrega: string
  dias_sin_corregir: number
  estado: string
}

export interface ComunicacionPreview {
  mensaje: string
  destinatarios: string[]
}

export interface ComunicacionEnvio {
  materia_id: string
  alumno_ids: string[]
  mensaje: string
}

export interface TrackingItem {
  alumno_nombre: string
  estado: 'Pending' | 'Sending' | 'OK' | 'Failed'
  ultima_actualizacion: string | null
}

export interface TrackingEstado {
  id: string
  items: TrackingItem[]
  estado_general: 'pending' | 'sending' | 'completed' | 'failed'
}

export interface MonitoreoEstudiante {
  legajo: string
  nombre: string
  apellido: string
  actividades_entregadas: number
  actividades_corregidas: number
  ultima_entrega: string | null
  estado: 'Al día' | 'Atrasado' | 'Sin entregas'
}
