## Why

activia-trace es una plataforma multi-tenant que consolida datos académicos sensibles y gestiona comunicación saliente. Hoy existe autenticación (C-03) pero **ningún endpoint está protegido por permisos**: cualquier usuario autenticado puede acceder a cualquier recurso. Sin un sistema de autorización fino, no podemos garantizar que un ALUMNO no acceda a datos de liquidaciones, que un PROFESOR vea solo sus comisiones, ni que un COORDINADOR administre equipos docentes. Este change implementa **RBAC con permisos finos** (`modulo:accion`) como catálogo administrable en base de datos, no hardcodeado, con un guard `require_permission` que declara el permiso mínimo requerido por endpoint.

## What Changes

- **Modelos `Rol`, `Permiso`, `RolPermiso`** — tres nuevas tablas ORM:
  - `Rol`: nombre (uppercase, seed: ALUMNO, TUTOR, PROFESOR, COORDINADOR, NEXO, ADMIN, FINANZAS), descripción, is_active.
  - `Permiso`: código (`modulo:accion`), módulo, acción, descripción, is_active.
  - `RolPermiso`: FK a Rol + FK a Permiso + `alcance` (`propio` | `global`). Sin `tenant_id` — el catálogo es global al sistema (shared).
- **Alembic Migración 003** — tablas `rol`, `permiso`, `rol_permiso` + seed data de la matriz completa de `03_actores_y_roles.md` §3.3.
- **Resolución de permisos efectivos** — función `resolve_effective_permissions(db, roles: list[str]) -> list[str]` que recibe los roles del `CurrentUser.roles`, consulta `RolPermiso` y retorna la unión de permisos. Cacheable por request.
- **Dependency `require_permission("modulo:accion")`** — factory que retorna una FastAPI dependency. Declara en cada endpoint el permiso mínimo. Sin él → 403. Diseñada para ser extendida en C-07 con resolución desde `Asignacion` + vigencia.
- **Permiso `(propio)` como metadata** — el `alcance` se almacena en `RolPermiso` pero **no se enforcea todavía**. C-07 implementará la lógica de scope. C-04 prepara el schema.
- **Catálogo administrable vía CRUD** — endpoints `GET /api/roles`, `GET /api/permisos`, `GET /api/roles/{id}/permisos` (solo lectura para MVP, POST/PUT reservados para cambio futuro).
- **Tests** — usuario sin permiso → 403, unión de roles, permiso `(propio)` vs global, catálogo administrable, seed data correcta.

## Capabilities

### New Capabilities
- `catalogo-roles`: Entidad Rol con seed de los 7 roles del dominio (ALUMNO, TUTOR, PROFESOR, COORDINADOR, NEXO, ADMIN, FINANZAS). CRUD de lectura para consulta del catálogo.
- `catalogo-permisos`: Entidad Permiso con seed de todos los permisos `modulo:accion` definidos en la matriz. Catálogo administrable vía endpoint.
- `matriz-rol-permiso`: Entidad RolPermiso que relaciona roles con permisos, incluyendo el campo `alcance` (`propio` | `global`). Seed de la matriz completa de `03_actores_y_roles.md` §3.3.
- `resolucion-permisos`: Función server-side que resuelve los permisos efectivos de un usuario a partir de sus roles (unión de permisos de todos sus roles vía RolPermiso).
- `guard-require-permission`: Dependency factory `require_permission("modulo:accion")` para FastAPI. Declara el permiso requerido en cada endpoint. Fail-closed: sin permiso explícito → 403.

### Modified Capabilities
<!-- No existing capabilities are modified. C-03 (auth) remains unchanged; C-04 adds the authorization layer on top. -->

## Impact

- **New models**: `app/models/rol.py`, `app/models/permiso.py`, `app/models/rol_permiso.py` — models globales (sin `TenantScopedMixin`, el catálogo es shared).
- **New schemas (Pydantic)**: `app/schemas/rbac.py` — `RolResponse`, `PermisoResponse`, `RolPermisoResponse`, `RolConPermisosResponse`.
- **New repositories**: `app/repositories/rol_repository.py`, `app/repositories/permiso_repository.py`, `app/repositories/rol_permiso_repository.py`.
- **New service**: `app/services/permiso_service.py` — `resolve_effective_permissions()`, `check_permission()`.
- **New router**: `app/api/v1/routers/roles.py` — catálogo de roles/permisos (solo lectura por ahora).
- **Modified `app/core/dependencies.py`**: agregar `require_permission` factory.
- **Modified `app/models/__init__.py`**: exportar nuevos modelos.
- **Modified `app/repositories/__init__.py`**: exportar nuevos repos.
- **Modified `app/api/v1/router.py`**: agregar router de roles al prefix `/api/v1`.
- **Alembic Migración 003**: `create_rol_permiso_rol_permiso_tables` + seed data de la matriz.
- **Governance**: CRITICAL — RBAC es el corazón de la autorización del sistema. Cada decisión de diseño debe ser explícita con alternativas consideradas y tradeoffs documentados.
