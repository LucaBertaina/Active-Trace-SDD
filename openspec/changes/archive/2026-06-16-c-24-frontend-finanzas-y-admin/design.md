## Context

**activia-trace** es una SPA React 18 + TypeScript + Vite con estructura feature-based. El shell (`C-21`) ya está en producción con layout, auth, sidebar y routing. Los backends de FINANZAS (`C-18 liquidaciones-y-honorarios`) y ADMIN (`C-06 estructura-academica`, `C-07 usuarios`, `C-19 panel-auditoria-metricas`) ya están implementados y operativos.

Este change añade **dos features nuevas** (`finanzas/` y `admin/`) que consumen los endpoints existentes. No hay cambios en backend ni en la estructura del shell — solo extensión de rutas y navegación.

### Stack relevante
- React 18 + TypeScript + Vite
- TanStack Query (server state — staleTime 5min, retry 1)
- React Hook Form + Zod (forms con `extra='forbid'` en schemas)
- Tailwind CSS + shadcn/ui (componentes base)
- Axios (cliente centralizado `@/shared/services/api`)
- Lazy-loading con `React.lazy()` + `<Suspense>`

## Goals / Non-Goals

**Goals:**
- Proveer UI completa para FINANZAS: liquidaciones del período, historial, cierre, grilla salarial ABM, gestión de facturas.
- Proveer UI completa para ADMIN: estructura académica (carreras/cohortes/materias), usuarios del tenant, panel de auditoría con métricas y log.
- Extender la navegación lateral (sidebar) con las nuevas secciones.
- Seguir los mismos patrones de `C-22` y `C-23`: lazy-loaded pages, hooks de TanStack Query por feature, servicios delegados al API client.

**Non-Goals:**
- NO modificar el backend (endpoints ya existen en `C-06`, `C-07`, `C-18`, `C-19`).
- NO modificar el shell de auth/layout existente (solo extender `useNavigation` y `App.tsx`).
- NO implementar exportación CSV de auditoría (se puede agregar después como mejora).
- NO implementar coloquios ni encuentros (ya cubiertos en `C-23`).

## Decisions

### D1 — Estructura de directorios

Se crearán dos feature modules siguiendo la misma convención que `features/coordinacion/`:

```
features/finanzas/
  pages/
    LiquidacionesPeriodoPage.tsx    ← Vista del período + KPIs
    LiquidacionDetailPage.tsx       ← Detalle de una liquidación
    HistorialLiquidacionesPage.tsx  ← Historial paginado
    GrillaSalarialPage.tsx          ← ABM salario base + plus
    FacturasPage.tsx                ← CRUD facturas
  components/
    LiquidacionPreviewTable.tsx     ← Tabla de preview del período
    LiquidacionKPICards.tsx         ← Cards de KPIs (totales, cantidades)
    LiquidacionSegmentFilter.tsx    ← Tabs/Filtros (General / NEXO / Factura)
    SalarioBaseForm.tsx             ← Formulario salario base
    SalarioPlusForm.tsx             ← Formulario salario plus
    FacturaForm.tsx                 ← Formulario factura
    FacturaEstadoBadge.tsx          ← Badge de estado (Pendiente/Abonada)
  hooks/
    useLiquidaciones.ts             ← TanStack Query hooks
    useGrillaSalarial.ts           ← TanStack Query hooks
    useFacturas.ts                  ← TanStack Query hooks
  services/
    liquidacionesService.ts         ← API calls a /api/v1/liquidaciones/*
    salariosService.ts              ← API calls a /api/v1/salarios/*
    facturasService.ts              ← API calls a /api/v1/facturas/*
  types/
    index.ts                        ← Interfaces para Liquidacion, SalarioBase, SalarioPlus, Factura

features/admin/
  pages/
    AdminDashboardPage.tsx          ← Dashboard de admin con cards de acceso
    CarrerasListPage.tsx            ← Listado de carreras
    CarreraFormPage.tsx             ← Crear/editar carrera
    CohortesListPage.tsx            ← Listado de cohortes
    CohorteFormPage.tsx             ← Crear/editar cohorte
    MateriasListPage.tsx            ← Listado de materias
    MateriaFormPage.tsx             ← Crear/editar materia
    UsuariosListPage.tsx            ← Listado de usuarios con filtros
    UsuarioFormPage.tsx             ← Crear/editar usuario
    AuditoriaDashboardPage.tsx      ← Panel de métricas (acciones/día, comunicaciones, interacciones)
    AuditoriaLogPage.tsx            ← Log completo con filtros
  components/
    CarreraTable.tsx                ← Tabla de carreras
    CohorteTable.tsx                ← Tabla de cohortes
    MateriaTable.tsx                ← Tabla de materias
    UsuarioTable.tsx                ← Tabla de usuarios
    AuditoriaMetricCards.tsx        ← Cards resumen de métricas
    AccionesPorDiaChart.tsx         ← Gráfico de acciones por día
    EstadoComunicacionesTable.tsx   ← Tabla de estado de comunicaciones
    AuditoriaLogTable.tsx           ← Tabla del log de auditoría
    AuditFilterBar.tsx              ← Barra de filtros (fechas, materia, actor)
  hooks/
    useCarreras.ts                  ← TanStack Query hooks
    useCohortes.ts                  ← TanStack Query hooks
    useMaterias.ts                  ← TanStack Query hooks
    useUsuarios.ts                  ← TanStack Query hooks
    useAuditoria.ts                 ← TanStack Query hooks
  services/
    carrerasService.ts              ← API calls a /api/v1/admin/carreras
    cohortesService.ts              ← API calls a /api/v1/admin/cohortes
    materiasService.ts              ← API calls a /api/v1/admin/materias
    usuariosService.ts              ← API calls a /api/v1/admin/usuarios
    auditoriaService.ts             ← API calls a /api/v1/auditoria/*
  types/
    index.ts                        ← Interfaces para Carrera, Cohorte, Materia, Usuario, AuditLog
```

**Rationale**: Sigue exactamente el mismo patrón que `features/coordinacion/` (subdirectorios por feature con separación de concerns). Cada feature module es autocontenido: pages, components, hooks, services, types.

### D2 — Patrón de TanStack Query

Cada feature expone hooks que envuelven llamadas a servicios. Ejemplo para `useLiquidaciones`:

```typescript
// hooks/useLiquidaciones.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { liquidacionesService } from '../services/liquidacionesService'

const LIQUIDACIONES_KEYS = {
  preview: (cohorteId: string, periodo: string) => ['liquidaciones', 'preview', cohorteId, periodo] as const,
  list: (filters?: Record<string, unknown>) => ['liquidaciones', 'list', filters] as const,
  detail: (id: string) => ['liquidaciones', id] as const,
}

export function useLiquidacionPreview(cohorteId: string, periodo: string) {
  return useQuery({
    queryKey: LIQUIDACIONES_KEYS.preview(cohorteId, periodo),
    queryFn: () => liquidacionesService.preview(cohorteId, periodo),
    enabled: !!cohorteId && !!periodo,
  })
}

export function useCerrarLiquidacion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => liquidacionesService.cerrar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['liquidaciones'] })
    },
  })
}
```

**Rationale**: Patrón probado en `C-22` / `C-23`. Los query keys siguen la convención `['domain', 'subdomain', ...params]`. Invalidación granular tras mutaciones.

### D3 — Patrón de formularios (React Hook Form + Zod)

Cada formulario ABM sigue esta estructura:

```typescript
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'

const carreraSchema = z.object({
  codigo: z.string().min(1, 'Requerido').max(20),
  nombre: z.string().min(1, 'Requerido').max(200),
  descripcion: z.string().max(500).optional(),
})

type CarreraFormData = z.infer<typeof carreraSchema>

// En el componente:
const form = useForm<CarreraFormData>({
  resolver: zodResolver(carreraSchema),
  defaultValues: { codigo: '', nombre: '', descripcion: '' },
})
```

Los schemas Zod se definen inline en la page/form component. Los types se infieren con `z.infer<>`. No se duplican tipos manualmente.

### D4 — Routing y navegación

Se agregan estas rutas en `App.tsx`:

```
/finanzas/liquidaciones        ← LiquidacionesPeriodoPage (permiso: liquidaciones:ver)
/finanzas/liquidaciones/:id    ← LiquidacionDetailPage (permiso: liquidaciones:ver)
/finanzas/liquidaciones/historial ← HistorialLiquidacionesPage (permiso: liquidaciones:ver)
/finanzas/grilla-salarial      ← GrillaSalarialPage (permiso: liquidaciones:ver)
/finanzas/facturas             ← FacturasPage (permiso: liquidaciones:gestionar-facturas)

/admin                         ← AdminDashboardPage (permiso: estructura:gestionar)
/admin/carreras                ← CarrerasListPage (permiso: estructura:gestionar)
/admin/carreras/nuevo          ← CarreraFormPage (permiso: estructura:gestionar)
/admin/carreras/:id/editar     ← CarreraFormPage (permiso: estructura:gestionar)
/admin/cohortes                ← CohortesListPage (permiso: estructura:gestionar)
/admin/cohortes/nuevo          ← CohorteFormPage (permiso: estructura:gestionar)
/admin/cohortes/:id/editar     ← CohorteFormPage (permiso: estructura:gestionar)
/admin/materias                ← MateriasListPage (permiso: estructura:gestionar)
/admin/materias/nuevo          ← MateriaFormPage (permiso: estructura:gestionar)
/admin/materias/:id/editar     ← MateriaFormPage (permiso: estructura:gestionar)
/admin/usuarios                ← UsuariosListPage (permiso: usuarios:gestionar)
/admin/usuarios/nuevo          ← UsuarioFormPage (permiso: usuarios:gestionar)
/admin/usuarios/:id/editar     ← UsuarioFormPage (permiso: usuarios:gestionar)
/admin/auditoria               ← AuditoriaDashboardPage (permiso: auditoria:ver)
/admin/auditoria/log           ← AuditoriaLogPage (permiso: auditoria:ver)
```

Las rutas de FINANZAS van dentro de `<PermissionRoute permission="liquidaciones:ver">`.
Las rutas de ADMIN van dentro de `<PermissionRoute permission="estructura:gestionar">` (estructura y auditoría) y `<PermissionRoute permission="usuarios:gestionar">` (usuarios).

### D5 — Sidebar navigation (extensión de `useNavigation.ts`)

Se agregan nuevos nav items en `ALL_NAV_ITEMS`:

```typescript
// En useNavigation.ts — nuevos items:
{
  label: 'Admin',
  icon: Settings,  // lucide-react
  path: '/admin',
  requiredPermission: 'estructura:gestionar',
},
{
  label: 'Liquidaciones',
  icon: DollarSign,  // ya existe
  path: '/finanzas/liquidaciones',
  requiredPermission: 'liquidaciones:ver',
},
{
  label: 'Auditoría',
  icon: ClipboardCheck,  // ya existe
  path: '/admin/auditoria',
  requiredPermission: 'auditoria:ver',
},
```

El ícono `Settings` (de lucide-react) se importa y usa para Admin. Los items existentes de Liquidaciones y Auditoría en `useNavigation.ts` se actualizan para apuntar a las nuevas rutas.

**Rationale**: Sidebar items ya existían para Liquidaciones y Auditoría pero apuntaban a rutas placeholder `.` Ahora tienen rutas reales.

### D6 — Manejo de estados (loading / empty / error)

Cada página que consume TanStack Query sigue este patrón:

```typescript
function LiquidacionesPeriodoPage() {
  const { data, isLoading, isError, error } = useLiquidacionPreview(cohorteId, periodo)

  if (isLoading) return <Spinner variant="full-page" size="lg" />
  if (isError) return <ErrorAlert message={(error as ApiError).message} />
  if (!data || data.items.length === 0) return <EmptyState message="No hay liquidaciones para este período" />

  return <LiquidacionPreviewTable items={data.items} kpis={data.kpis} />
}
```

Se reusan los componentes compartidos `<Spinner>`, el patrón de `<ErrorAlert>` (inline, no hay componente compartido aún — se crea inline con `Alert` de shadcn/ui) y `<EmptyState>` (también inline con `Alert` o mensaje directo).

### D7 — API endpoints consumidos

| Feature | Endpoint | Método | Permiso |
|---------|----------|--------|---------|
| Liquidaciones | `/api/v1/liquidaciones/preview` | GET | `liquidaciones:ver` |
| Liquidaciones | `/api/v1/liquidaciones/` | GET | `liquidaciones:ver` |
| Liquidaciones | `/api/v1/liquidaciones/{id}` | GET | `liquidaciones:ver` |
| Liquidaciones | `/api/v1/liquidaciones/{id}/cerrar` | POST | `liquidaciones:cerrar` |
| Grilla salarial | `/api/v1/salarios/base` | GET/POST | `liquidaciones:ver` / `liquidaciones:configurar-salarios` |
| Grilla salarial | `/api/v1/salarios/base/{id}` | PUT/DELETE | `liquidaciones:configurar-salarios` |
| Grilla salarial | `/api/v1/salarios/plus` | GET/POST | `liquidaciones:ver` / `liquidaciones:configurar-salarios` |
| Grilla salarial | `/api/v1/salarios/plus/{id}` | PUT/DELETE | `liquidaciones:configurar-salarios` |
| Facturas | `/api/v1/facturas/` | GET/POST | `liquidaciones:gestionar-facturas` |
| Facturas | `/api/v1/facturas/{id}` | GET | `liquidaciones:gestionar-facturas` |
| Facturas | `/api/v1/facturas/{id}/estado` | PATCH | `liquidaciones:gestionar-facturas` |
| Carreras | `/api/v1/admin/carreras` | GET/POST | `estructura:gestionar` |
| Carreras | `/api/v1/admin/carreras/{id}` | GET/PATCH/DELETE | `estructura:gestionar` |
| Cohortes | `/api/v1/admin/cohortes` | GET/POST | `estructura:gestionar` |
| Cohortes | `/api/v1/admin/cohortes/{id}` | GET/PATCH/DELETE | `estructura:gestionar` |
| Materias | `/api/v1/admin/materias` | GET/POST | `estructura:gestionar` |
| Materias | `/api/v1/admin/materias/{id}` | GET/PATCH/DELETE | `estructura:gestionar` |
| Usuarios | `/api/v1/admin/usuarios/` | GET/POST | `usuarios:gestionar` |
| Usuarios | `/api/v1/admin/usuarios/{id}` | GET/PATCH/DELETE | `usuarios:gestionar` |
| Auditoría | `/api/v1/auditoria/acciones-por-dia` | GET | `auditoria:ver` |
| Auditoría | `/api/v1/auditoria/estado-comunicaciones` | GET | `auditoria:ver` |
| Auditoría | `/api/v1/auditoria/interacciones` | GET | `auditoria:ver` |
| Auditoría | `/api/v1/auditoria/ultimas-acciones` | GET | `auditoria:ver` |

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| **Permisos incorrectos**: Usar `liquidaciones:gestionar-facturas` en lugar de `liquidaciones:*` para facturas puede dejar fuera a usuarios FINANZAS sin ese permiso específico. | Verificar en backend que los endpoints de facturas usen `liquidaciones:gestionar-facturas`. Si no existe, mapear a `liquidaciones:*`. |
| **Carga inicial pesada**: El panel de auditoría con 4 queries paralelas (acciones/día, comunicaciones, interacciones, últimas acciones) puede ser lento. | Usar `useQueries` de TanStack Query con parallel fetching. Cada query tiene su propio loading state. El dashboard se renderiza progresivamente. |
| **Formularios de usuario**: Los campos PII (DNI, CUIL, CBU) están cifrados en backend. El frontend nunca debe mostrar valores cifrados ni hasheados. | El backend descifra para usuarios autorizados (ADMIN). El frontend simplemente muestra `UsuarioResponse` tal como llega. |
| **Sidebar duplicada**: Coexistencia de rutas viejas (Liquidaciones apuntaba a `/liquidaciones` sin página) y nuevas. | Las rutas viejas se redirigen con `<Navigate>` similar al patrón existente `/equipos → /coordinacion/equipos`. |
| **Estado de cierre**: Cerrar una liquidación ya cerrada debe mostrar error claro. | El backend responde 409 Conflict. El frontend captura el error y muestra toast con el mensaje del backend. |
