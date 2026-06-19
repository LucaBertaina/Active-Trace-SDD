// ── Estructura Académica ──

export interface Carrera {
  id: string
  codigo: string
  nombre: string
  activa: boolean
  created_at: string
  updated_at: string
}

export interface CarreraFormData {
  codigo: string
  nombre: string
  activa?: boolean
}

export interface Cohorte {
  id: string
  nombre: string
  carrera_id: string
  carrera_nombre?: string
  activo: boolean
  created_at: string
  updated_at: string
}

export interface CohorteFormData {
  nombre: string
  carrera_id: string
  anio?: number
}

export interface Materia {
  id: string
  codigo: string
  nombre: string
  activa: boolean
  created_at: string
  updated_at: string
}

export interface MateriaFormData {
  codigo: string
  nombre: string
  activa?: boolean
}

// ── Usuarios ──
// Los tipos reflejan EXACTAMENTE la respuesta del backend (usuarios.py schemas).
// Usuario → UsuarioListResponse (lista, sin PII)
// UsuarioFormData → UsuarioCreate (request de creación)

export interface Usuario {
  id: string
  nombre: string
  apellidos: string
  email: string
  legajo?: string
  regional?: string
  facturador: boolean
  estado: string
  is_active: boolean
  created_at: string
  updated_at?: string
}

export interface UsuarioFormData {
  nombre: string
  apellidos: string
  email: string
  password?: string
  legajo?: string
  dni?: string
  cuil?: string
  cbu?: string
  alias_cbu?: string
  banco?: string
  regional?: string
  legajo_profesional?: string
  facturador?: boolean
}

// ── Auditoría ──

export interface AuditLogEntry {
  id: string
  fecha_hora: string
  actor: string
  actor_id: string
  accion: string
  detalle: string | Record<string, unknown> | null
  materia?: string
  materia_id?: string
  ip?: string
}

export interface AccionesPorDia {
  fecha: string
  total: number
}

export interface EstadoComunicacion {
  docente: string
  materia: string
  pendientes: number
  enviados: number
  errores: number
  totales: number
}

export interface Interaccion {
  actor_id: string
  materia_id?: string
  accion: string
  total: number
  actor_nombre: string
  materia_nombre?: string
}

export interface UltimasAccionesEntry {
  id: string
  fecha_hora: string
  actor: string
  actor_id: string
  accion: string
  detalle: string | Record<string, unknown> | null
  materia?: string
  ip?: string
}

export interface AuditoriaFilters {
  desde?: string
  hasta?: string
  materia_id?: string
  actor_id?: string
  limit?: number
}
