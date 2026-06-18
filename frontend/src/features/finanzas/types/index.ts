// ── Liquidaciones ──

export interface LiquidacionPreviewItem {
  id: string
  usuario_id: string
  usuario_nombre: string
  usuario_apellido: string
  rol: string
  monto_base: number
  monto_plus: number
  total: number
  es_nexo: boolean
  excluido_por_factura: boolean
  estado: string
  periodo: string
  cohorte_id: string
}

export interface LiquidacionPreviewKPIs {
  total_sin_factura: number
  total_con_factura: number
  cantidad_docentes: number
  cantidad_nexos: number
  cantidad_excluidos_por_factura: number
}

export interface LiquidacionPreviewResponse {
  items: LiquidacionPreviewItem[]
  kpis: LiquidacionPreviewKPIs
  cohorte_id: string
  periodo: string
}

export interface LiquidacionResponse {
  id: string
  usuario_id: string
  usuario_nombre: string
  usuario_apellido: string
  rol: string
  monto_base: number
  monto_plus: number
  total: number
  es_nexo: boolean
  excluido_por_factura: boolean
  estado: 'ABIERTA' | 'CERRADA'
  periodo: string
  cohorte_id: string
  cohorte_nombre: string
  comisiones_detalle?: string
  created_at: string
  updated_at: string
}

// ── Grilla Salarial ──

export interface SalarioBase {
  id: string
  rol: string
  monto: number
  vigencia_desde: string
  vigencia_hasta?: string
  activo: boolean
}

export interface SalarioBaseFormData {
  rol: string
  monto: number
  vigencia_desde: string
  vigencia_hasta?: string
}

export interface SalarioPlus {
  id: string
  grupo: string
  rol: string
  monto: number
  vigencia_desde: string
  vigencia_hasta?: string
  activo: boolean
}

export interface SalarioPlusFormData {
  grupo: string
  rol: string
  monto: number
  vigencia_desde: string
  vigencia_hasta?: string
}

// ── Facturas ──

export interface Factura {
  id: string
  usuario_id: string
  usuario_nombre: string
  usuario_apellido: string
  periodo: string
  monto: number
  estado: 'PENDIENTE' | 'ABONADA'
  descripcion?: string
  fecha_creacion: string
  updated_at: string
}

export interface FacturaFormData {
  usuario_id: string
  periodo: string
  monto: number
  descripcion?: string
}

export type KPIResult = number | string
