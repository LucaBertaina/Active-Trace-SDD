## Why

**activia-trace** is a multi-tenant academic management platform. The FINANZAS and ADMIN modules already have full backend implementations (C-06 estructura-academica, C-07 usuarios, C-18 liquidaciones-y-honorarios, C-19 panel-auditoria-metricas) but no frontend interface to consume them. This change closes the last frontend gap, allowing FINANZAS users to manage liquidations, invoices and salary grids, and ADMIN users to manage academic structure, users, and audit panels — all through the existing React SPA shell.

## What Changes

### FINANZAS Feature (new `features/finanzas/`)
- **Liquidaciones del período**: Vista con preview de cálculo (GET `/api/v1/liquidaciones/preview`), segmentación por tipo (general / NEXO / excluido por factura), KPIs agregados (totales, cantidades), y acción de cierre (POST `/{id}/cerrar`).
- **Historial de liquidaciones**: Listado paginado con filtros por cohorte, período y estado (GET `/api/v1/liquidaciones/`).
- **Cerrar liquidación**: Botón de cierre con confirmación, validación de estado Abierta→Cerrada, feedback toast.
- **Grilla salarial ABM**: Tabla y formularios para SalarioBase y SalarioPlus (GET/POST/PUT/DELETE `/api/v1/salarios/base` y `/salarios/plus`).
- **Gestión de facturas**: CRUD de facturas + cambio de estado Pendiente→Abonada (GET/POST `/api/v1/facturas/`, PATCH `/{id}/estado`).

### ADMIN Feature (new `features/admin/`)
- **Estructura académica**: ABM completo de Carreras, Cohortes y Materias con listado, formularios de creación/edición y desactivación (GET/POST/PATCH/DELETE `/api/v1/admin/carreras`, `/admin/cohortes`, `/admin/materias`).
- **Usuarios del tenant**: CRUD de usuarios con filtros (estado, regional, búsqueda) (GET/POST/PATCH/DELETE `/api/v1/admin/usuarios/`).
- **Panel de auditoría y métricas**: Dashboard con acciones por día, estado de comunicaciones, interacciones por docente×materia, y log de últimas acciones (GET `/api/v1/auditoria/*`).
- **Log completo de auditoría**: Vista tabular paginada con filtros por rango de fechas, materia, actor, y exportación.

### Root Integration
- **App.tsx**: New lazy-loaded routes under `/admin/*` and `/finanzas/*` protected by `PermissionRoute`.
- **Sidebar navigation**: New nav items for "Liquidaciones", "Auditoría", "Admin" with permission gates.
- **useNavigation hook**: Extended with admin/finanzas nav items.

## Capabilities

### New Capabilities

- `finanzas-liquidaciones`: Vista del período con segmentación general/NEXO/factura, KPIs, cierre de liquidación e historial.
- `finanzas-grilla-salarial`: ABM de salario base y plus por rol/grupo con vigencia.
- `finanzas-facturas`: CRUD de facturas y cambio de estado Pendiente→Abonada.
- `admin-estructura-academica`: ABM de carreras, cohortes y materias con desactivación lógica.
- `admin-usuarios-tenant`: CRUD de usuarios del tenant con filtros.
- `admin-panel-auditoria`: Dashboard de métricas (acciones por día, estado comunicaciones, interacciones) y log completo de auditoría con filtros.
- `sidebar-nav-extend`: Extensión de navegación lateral con secciones Admin y Finanzas.

### Modified Capabilities

- *(none — this change adds new frontend features only, no backend spec changes)*

## Impact

| Area | Impact |
|------|--------|
| `frontend/src/App.tsx` | Add ~12 new lazy-loaded route entries under `/admin/*` and `/finanzas/*` |
| `frontend/src/features/layout/hooks/useNavigation.ts` | Add Admin and Finanzas nav items with permission gates |
| `frontend/src/features/finanzas/` | **New** — liquidaciones, facturas, grilla salarial pages |
| `frontend/src/features/admin/` | **New** — estructura, usuarios, auditoría pages |
| `frontend/src/shared/**` | Minor: possible new type definitions for finanzas/admin entities |
| `openspec/specs/` | 7 new spec directories under `frontend-finanzas-admin/` |
