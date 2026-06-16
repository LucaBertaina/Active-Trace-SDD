// ── Equipos Docentes ──

export interface EquipoAsignacion {
  id: string
  docente_id: string
  docente_nombre: string
  docente_apellido: string
  materia_id: string
  materia_nombre: string
  carrera: string
  cohorte: string
  rol: 'PROFESOR' | 'TUTOR' | 'NEXO' | 'COORDINADOR'
  vigencia_desde: string
  vigencia_hasta: string
  estado: 'activo' | 'inactivo'
}

export interface UsuarioDocente {
  id: string
  nombre: string
  apellido: string
  email: string
  identificacion_fiscal: string
  datos_bancarios: string
  regional: string
  rol: 'PROFESOR' | 'TUTOR' | 'NEXO' | 'COORDINADOR'
  activo: boolean
  created_at: string
  updated_at: string
}

export interface AsignacionRequest {
  docente_id: string
  materia_id: string
  carrera: string
  cohorte: string
  rol: string
  vigencia_desde: string
  vigencia_hasta: string
}

export interface AsignacionMasivaRequest {
  docente_ids: string[]
  materia_id: string
  carrera: string
  cohorte: string
  rol: string
  vigencia_desde: string
  vigencia_hasta: string
}

export interface ClonarRequest {
  origen_materia_id: string
  origen_carrera: string
  origen_cohorte: string
  destino_materia_id: string
  destino_carrera: string
  destino_cohorte: string
}

export interface VigenciaUpdate {
  vigencia_desde: string
  vigencia_hasta: string
}

export interface EquipoFilters {
  estado?: string
  materia?: string
  rol?: string
  carrera?: string
  cohorte?: string
  docente?: string
  page?: number
  page_size?: number
}

// ── Avisos ──

export type AlcanceAviso = 'global' | 'materia' | 'cohorte'
export type SeveridadAviso = 'info' | 'warning' | 'critical'

export interface Aviso {
  id: string
  titulo: string
  cuerpo: string
  alcance: AlcanceAviso
  materia_id?: string
  materia_nombre?: string
  cohorte_id?: string
  cohorte_nombre?: string
  severidad: SeveridadAviso
  roles_destinatarios: string[]
  vigencia_desde: string
  vigencia_hasta: string
  orden: number
  require_ack: boolean
  activo: boolean
  created_at: string
  updated_at: string
}

export interface AvisoFormData {
  titulo: string
  cuerpo: string
  alcance: AlcanceAviso
  materia_id?: string
  cohorte_id?: string
  severidad: SeveridadAviso
  roles_destinatarios: string[]
  vigencia_desde: string
  vigencia_hasta: string
  orden: number
  require_ack: boolean
  activo: boolean
}

export interface AvisoFilters {
  titulo?: string
  severidad?: string
  activo?: string
  alcance?: string
  fecha_desde?: string
  fecha_hasta?: string
  page?: number
  page_size?: number
}

// ── Tareas Internas ──

export type EstadoTarea = 'Abierta' | 'En_progreso' | 'Completada' | 'Cancelada'

export interface Tarea {
  id: string
  titulo: string
  descripcion: string
  docente_asignado_id: string
  docente_asignado_nombre: string
  asignador_id: string
  asignador_nombre: string
  materia_id?: string
  materia_nombre?: string
  estado: EstadoTarea
  criterio_cierre?: string
  created_at: string
  updated_at: string
  dias_transcurridos: number
  comentarios: Comentario[]
}

export interface Comentario {
  id: string
  tarea_id: string
  usuario_id: string
  usuario_nombre: string
  contenido: string
  created_at: string
}

export interface TareaFormData {
  titulo: string
  descripcion: string
  docente_asignado_id: string
  materia_id?: string
  criterio_cierre?: string
}

export interface TareaFilters {
  estado?: string
  materia?: string
  asignador?: string
  docente_asignado?: string
  busqueda?: string
  page?: number
  page_size?: number
}

// ── Monitores ──

export interface AlumnoEstado {
  legajo: string
  nombre: string
  apellido: string
  materia_nombre: string
  comision: string
  regional: string
  estado_actividad: string
  ultima_actividad: string | null
  actividades_aprobadas: number
  total_actividades: number
  porcentaje: number
}

export interface MonitorFilters {
  materia?: string
  regional?: string
  comision?: string
  busqueda?: string
  estado?: string
  fecha_desde?: string
  fecha_hasta?: string
  page?: number
  page_size?: number
}

// ── Encuentros ──

export interface Encuentro {
  id: string
  materia_id: string
  materia_nombre: string
  docente_id: string
  docente_nombre: string
  fecha: string
  horario: string
  titulo: string
  estado: string
  enlace_videoconferencia?: string
  grabacion_url?: string
  comentario_interno?: string
}

export interface EncuentroFilters {
  materia?: string
  docente?: string
  fecha_desde?: string
  fecha_hasta?: string
  estado?: string
  page?: number
  page_size?: number
}

// ── Coloquios ──

export interface Convocatoria {
  id: string
  materia_id: string
  materia_nombre: string
  nombre_instancia: string
  dias_disponibles: string[]
  cupos_por_dia: number
  alumnos_convocados: number
  reservas_activas: number
  cupos_libres: number
  estado: string
  created_at: string
  updated_at: string
}

export interface MetricasColoquios {
  total_alumnos: number
  instancias_activas: number
  reservas_activas: number
  notas_registradas: number
  distribucion_estados: { nombre: string; valor: number }[]
  reservas_por_dia: { fecha: string; cantidad: number }[]
}

export interface ColoquioFormData {
  materia_id: string
  nombre_instancia: string
  dias_disponibles: string[]
  cupos_por_dia: number
}

export interface Reserva {
  id: string
  alumno_nombre: string
  materia_nombre: string
  dia: string
  horario: string
  convocatoria_id: string
  convocatoria_nombre: string
}

// ── Setup Cuatrimestre ──

export interface Cohorte {
  id?: string
  identificador: string
  nombre: string
  vigencia_desde: string
  vigencia_hasta: string
}

export interface Programa {
  materia_id: string
  materia_nombre: string
  carrera: string
  cohorte_id: string
  archivo?: File
}

export interface FechaEvaluacion {
  id?: string
  materia_id: string
  materia_nombre: string
  tipo: 'parcial' | 'tp' | 'coloquio'
  fecha: string
  descripcion: string
}
