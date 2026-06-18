## 1. Setup & Shared Types

- [x] 1.1 Create `features/finanzas/` directory structure (`pages/`, `components/`, `hooks/`, `services/`, `types/`)
- [x] 1.2 Create `features/admin/` directory structure (`pages/`, `components/`, `hooks/`, `services/`, `types/`)
- [x] 1.3 Define shared TypeScript interfaces for finanzas domain: `LiquidacionPreviewItem`, `LiquidacionResponse`, `KPIResult`, `SalarioBase`, `SalarioPlus`, `Factura` in `features/finanzas/types/index.ts`
- [x] 1.4 Define shared TypeScript interfaces for admin domain: `Carrera`, `Cohorte`, `Materia`, `Usuario`, `AuditLogEntry`, `AccionesPorDia`, `EstadoComunicacion`, `Interaccion` in `features/admin/types/index.ts`

## 2. FINANZAS — Liquidaciones (API services + TanStack Query hooks)

- [x] 2.1 Create `features/finanzas/services/liquidacionesService.ts` with methods: `preview(cohorteId, periodo)`, `listar(filters)`, `obtener(id)`, `cerrar(id)`
- [x] 2.2 Create `features/finanzas/hooks/useLiquidaciones.ts` with TanStack Query hooks: `useLiquidacionPreview`, `useLiquidacionesList`, `useLiquidacionDetail`, `useCerrarLiquidacion`

## 3. FINANZAS — Liquidaciones (Pages)

- [x] 3.1 Create `LiquidacionesPeriodoPage.tsx` — selector cohorte+periodo, tabla de preview con segmentación (General/NEXO/Factura), KPIs cards, botón de cierre con confirmación dialog
- [x] 3.2 Create `LiquidacionDetailPage.tsx` — detalle de liquidación individual con botón de cierre condicional
- [x] 3.3 Create `HistorialLiquidacionesPage.tsx` — listado paginado con filtros (cohorte, período, estado) y enlace al detalle

## 4. FINANZAS — Grilla Salarial (API services + hooks + pages)

- [x] 4.1 Create `features/finanzas/services/salariosService.ts` with methods: `listarBase()`, `crearBase(data)`, `actualizarBase(id, data)`, `eliminarBase(id)`, `listarPlus()`, `crearPlus(data)`, `actualizarPlus(id, data)`, `eliminarPlus(id)`
- [x] 4.2 Create `features/finanzas/hooks/useGrillaSalarial.ts` with TanStack Query hooks: `useSalariosBase`, `useSalariosPlus`, `useCrearSalarioBase`, `useActualizarSalarioBase`, `useEliminarSalarioBase`, `useCrearSalarioPlus`, `useActualizarSalarioPlus`, `useEliminarSalarioPlus`
- [x] 4.3 Create `GrillaSalarialPage.tsx` — dos secciones (Base + Plus), cada una con tabla + botón crear + modal de formulario (React Hook Form + Zod)

## 5. FINANZAS — Facturas (API services + hooks + pages)

- [x] 5.1 Create `features/finanzas/services/facturasService.ts` with methods: `listar(filters)`, `obtener(id)`, `crear(data)`, `cambiarEstado(id, estado)`
- [x] 5.2 Create `features/finanzas/hooks/useFacturas.ts` with TanStack Query hooks: `useFacturasList`, `useFacturaDetail`, `useCrearFactura`, `useCambiarEstadoFactura`
- [x] 5.3 Create `FacturasPage.tsx` — listado paginado con tabla, botón crear, botón "Marcar como Abonada" con confirmación

## 6. ADMIN — Estructura Académica (API services + hooks + pages)

- [x] 6.1 Create `features/admin/services/carrerasService.ts` with methods: `listar()`, `obtener(id)`, `crear(data)`, `actualizar(id, data)`, `desactivar(id)`
- [x] 6.2 Create `features/admin/services/cohortesService.ts` with methods: `listar(carreraId?)`, `obtener(id)`, `crear(data)`, `actualizar(id, data)`, `desactivar(id)`
- [x] 6.3 Create `features/admin/services/materiasService.ts` with methods: `listar(estado?)`, `obtener(id)`, `crear(data)`, `actualizar(id, data)`, `desactivar(id)`
- [x] 6.4 Create `features/admin/hooks/useCarreras.ts`, `useCohortes.ts`, `useMaterias.ts` with full TanStack Query hooks (list, detail, create, update, delete mutations)
- [x] 6.5 Create pages: `CarrerasListPage.tsx`, `CarreraFormPage.tsx`, `CohortesListPage.tsx`, `CohorteFormPage.tsx`, `MateriasListPage.tsx`, `MateriaFormPage.tsx` — listados con tabla + formularios con React Hook Form + Zod

## 7. ADMIN — Usuarios del Tenant (API services + hooks + pages)

- [x] 7.1 Create `features/admin/services/usuariosService.ts` with methods: `listar(filters)`, `obtener(id)`, `crear(data)`, `actualizar(id, data)`, `desactivar(id)`
- [x] 7.2 Create `features/admin/hooks/useUsuarios.ts` with TanStack Query hooks: `useUsuariosList`, `useUsuarioDetail`, `useCrearUsuario`, `useActualizarUsuario`, `useDesactivarUsuario`
- [x] 7.3 Create `UsuariosListPage.tsx` — tabla paginada con filtros (búsqueda, estado, regional) + botón crear
- [x] 7.4 Create `UsuarioFormPage.tsx` — formulario completo con campos PII (DNI, CUIL, CBU), validación Zod, modo crear/editar

## 8. ADMIN — Panel de Auditoría (API services + hooks + pages)

- [x] 8.1 Create `features/admin/services/auditoriaService.ts` with methods: `accionesPorDia(filters)`, `estadoComunicaciones(filters)`, `interacciones(filters)`, `ultimasAcciones(filters)`
- [x] 8.2 Create `features/admin/hooks/useAuditoria.ts` with TanStack Query hooks: `useAccionesPorDia`, `useEstadoComunicaciones`, `useInteracciones`, `useUltimasAcciones`
- [x] 8.3 Create `AuditoriaDashboardPage.tsx` — dashboard con 4 secciones en paralelo: gráfico de acciones/día, tabla de comunicaciones, tabla de interacciones, timeline de últimas acciones. Filtros de fecha globales.
- [x] 8.4 Create `AuditoriaLogPage.tsx` — log completo con filtros (fechas, materia, actor) y tabla paginada

## 9. Root Integration — App.tsx Routing + Sidebar Nav

- [x] 9.1 Add lazy imports and route entries in `App.tsx` for all FINANZAS pages under `<PermissionRoute permission="liquidaciones:ver">`: `/finanzas/liquidaciones`, `/finanzas/liquidaciones/:id`, `/finanzas/liquidaciones/historial`, `/finanzas/grilla-salarial`, `/finanzas/facturas`
- [x] 9.2 Add lazy imports and route entries in `App.tsx` for all ADMIN pages: under `<PermissionRoute permission="estructura:gestionar">`: `/admin`, `/admin/carreras/*`, `/admin/cohortes/*`, `/admin/materias/*`, `/admin/auditoria`, `/admin/auditoria/log`; under `<PermissionRoute permission="usuarios:gestionar">`: `/admin/usuarios/*`
- [x] 9.3 Add legacy redirects: `/liquidaciones → /finanzas/liquidaciones`, `/auditoria → /admin/auditoria`
- [x] 9.4 Update `features/layout/hooks/useNavigation.ts`: add "Admin" nav item (`Settings` icon), update "Liquidaciones" path to `/finanzas/liquidaciones`, update "Auditoría" path to `/admin/auditoria`, add `Settings` to lucide-react imports

## 10. AdminDashboard Landing Page

- [x] 10.1 Create `AdminDashboardPage.tsx` — dashboard con cards de acceso rápido a cada sub-sección admin (carreras, cohortes, materias, usuarios, auditoría). Filtrado por permisos del usuario.
