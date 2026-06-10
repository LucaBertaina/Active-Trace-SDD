## 1. Models — SQLAlchemy ORM (Rol, Permiso, RolPermiso)

- [x] 1.1 **RED**: Write failing tests for `Rol` model — fields (id, nombre, descripcion, is_active), unique constraint on nombre, TimestampedMixin mixin, NOT TenantScopedMixin
- [x] 1.2 **GREEN**: Create `models/rol.py` — `Rol(Base, TimeStampedMixin)` with `nombre: str` (unique, uppercase), `descripcion: str`, `is_active: bool`. NO TenantScopedMixin.
- [x] 1.3 **RED**: Write failing tests for `Permiso` model — fields (id, codigo, modulo, accion, descripcion, is_active), unique constraint on codigo
- [x] 1.4 **GREEN**: Create `models/permiso.py` — `Permiso(Base, TimeStampedMixin)` with `codigo: str` (unique, format "modulo:accion"), `modulo: str`, `accion: str`, `descripcion: str`, `is_active: bool`
- [x] 1.5 **RED**: Write failing tests for `RolPermiso` model — fields (id, rol_id FK, permiso_id FK, alcance), unique constraint on (rol_id, permiso_id), check constraint on alcance IN ('propio', 'global')
- [x] 1.6 **GREEN**: Create `models/rol_permiso.py` — `RolPermiso(Base, TimeStampedMixin)` with `rol_id: FK→rol.id`, `permiso_id: FK→permiso.id`, `alcance: str` (check IN 'propio','global'), `UNIQUE(rol_id, permiso_id)`
- [x] 1.7 Add all three models to `models/__init__.py` exports

## 2. Pydantic Schemas — RBAC DTOs

- [x] 2.1 Create `schemas/rbac.py` with request/response models (all `extra='forbid'`):
  - `RolResponse(id, nombre, descripcion, is_active, created_at, updated_at)`
  - `PermisoResponse(id, codigo, modulo, accion, descripcion, is_active)`
  - `RolPermisoResponse(id, rol_id, permiso_id, alcance)`
  - `RolConPermisosResponse(id, nombre, descripcion, permisos: list[PermisoEnRolResponse])`
  - `PermisoEnRolResponse(id, codigo, modulo, accion, descripcion, alcance)`

## 3. Repositories

- [x] 3.1 **RED**: Write failing tests for `RolRepository` — get_all (returns active roles), get_by_id (with FK relaciones), get_by_nombre
- [x] 3.2 **GREEN**: Create `repositories/rol_repository.py` — `RolRepository` with `get_all()`, `get_by_id()`, `get_by_nombre(nombre)`. Direct repo, NOT inheriting BaseRepository with tenant scope (no tiene tenant_id).
- [x] 3.3 **RED**: Write failing tests for `PermisoRepository` — get_all (with optional modulo filter), get_by_id, get_by_codigo, get_by_modulo
- [x] 3.4 **GREEN**: Create `repositories/permiso_repository.py` — `PermisoRepository` with `get_all(modulo=None)`, `get_by_id()`, `get_by_codigo(codigo)`, `get_by_modulo(modulo)`
- [x] 3.5 **RED**: Write failing tests for `RolPermisoRepository` — get_by_rol_id, get_by_permiso_id, get_permisos_by_roles(role_names: list[str])
- [x] 3.6 **GREEN**: Create `repositories/rol_permiso_repository.py` — `RolPermisoRepository` with `get_by_rol_id()`, `get_by_permiso_id()`, `get_permisos_by_roles(role_names) -> list[tuple(codigo, alcance)]` (query join Rol→RolPermiso→Permiso)
- [x] 3.7 Add all repositories to `repositories/__init__.py` exports

## 4. Seed Data — Migration 003

- [x] 4.1 Generate Alembic migration `003_create_rol_permiso_rol_permiso_tables` with:
  - Tables: `rol`, `permiso`, `rol_permiso` (with FK constraints, unique constraints, check constraint on alcance)
  - Seed data: 7 roles (ALUMNO, TUTOR, PROFESOR, COORDINADOR, NEXO, ADMIN, FINANZAS)
  - Seed data: 20 permissions (all from the matrix in §3.3)
  - Seed data: RolPermiso entries matching the complete matrix (with correct `alcance` per cell)
- [x] 4.2 **RED+REFACTOR**: Write failing test that migration 003 runs cleanly (up + down), then fix existing migration 001/002 tests to account for the new migration
- [x] 4.3 Run migration up and verify schema against model definitions

## 5. Permiso Service — Permission Resolution

- [x] 5.1 **RED**: Write failing tests for `resolve_effective_permissions` — single role, multiple roles union, empty roles, inactive role excluded
- [x] 5.2 **GREEN**: Implement `resolve_effective_permissions(db, roles: list[str], request) -> set[str]` in `services/permiso_service.py` — queries RolPermisoRepository.get_permisos_by_roles(), returns unique set of codigos, caches in `request.state.permisos`
- [x] 5.3 **RED**: Write failing tests for `check_permission` — permission exists returns True, missing returns False
- [x] 5.4 **GREEN**: Implement `check_permission(permiso_codigo: str, permisos_efectivos: set[str]) -> bool` — simple membership check
- [x] 5.5 **TRIANGULATE**: Test that `resolve_effective_permissions` returns same result for cached and uncached calls (request-level cache)
- [x] 5.6 **TRIANGULATE**: Test that alcance is NOT enforced (permisos with alcance='propio' are returned normally)

## 6. require_permission Dependency Guard

- [x] 6.1 **RED**: Write failing tests for `require_permission` factory — user with permission returns None (allows handler), user without permission returns 403, unauthenticated returns 401 (from get_current_user before permission check)
- [x] 6.2 **GREEN**: Implement `require_permission(permiso_codigo: str) -> Callable` in `core/dependencies.py` — factory that returns async dependency which: resolves CurrentUser via get_current_user, resolves effective permissions via permiso_service, checks permission via check_permission, raises 403 if missing
- [x] 6.3 **TRIANGULATE**: Test that multiple guards on same endpoint trigger only one DB query (request-level cache)
- [x] 6.4 **TRIANGULATE**: Test that ADMIN without explicit permission gets 403 (no implicit superuser bypass — e.g., ADMIN calling liquidaciones endpoint)

## 7. RBAC Catalog Router — Read-Only Endpoints

- [x] 7.1 **RED**: Write failing integration tests (using AsyncClient) for:
  - `GET /api/v1/roles` — returns all roles, 401 without auth
  - `GET /api/v1/roles/{id}` — returns role with permissions, 404 for invalid UUID
  - `GET /api/v1/permisos` — returns all permissions, filters by modulo
  - `GET /api/v1/roles/{id}/permisos` — returns permissions for role, includes alcance
- [x] 7.2 **GREEN**: Create `api/v1/routers/roles.py` with:
  - `GET /roles` — protected by `require_permission("estructura:gestionar")` (any authenticated user can READ the catalog, since it's shared data)
  - `GET /roles/{id}` — returns role detail with associated permissions
  - `GET /permisos` — lists all permissions, optional `?modulo=` filter
  - `GET /roles/{id}/permisos` — returns permissions for a specific role
- [x] 7.3 Wire router into `main.py` with `prefix="/api/v1"` matching existing pattern

## 8. Seed Data Integrity Tests

- [x] 8.1 Write test that seed data matches the matrix in `03_actores_y_roles.md` §3.3 exactly:
  - ALUMNO has 3 permissions (estado:ver, evaluaciones:reservar, avisos:confirmar)
  - TUTOR has 4 permissions (avisos:confirmar, atrasados:ver, correccion:detectar, encuentros:gestionar, guardias:registrar)
  - PROFESOR has 7 permissions (avisos:confirmar, calificaciones:importar, atrasados:ver, correccion:detectar, comunicacion:enviar, encuentros:gestionar, guardias:registrar, tareas:gestionar)
  - COORDINADOR has 10 permissions (avisos:confirmar, calificaciones:importar, atrasados:ver, correccion:detectar, comunicacion:enviar, comunicacion:aprobar, encuentros:gestionar, guardias:registrar, tareas:gestionar, avisos:publicar, equipos:asignar, auditoria:ver)
  - ADMIN has 13 permissions (avisos:confirmar, calificaciones:importar, atrasados:ver, correccion:detectar, comunicacion:enviar, comunicacion:aprobar, encuentros:gestionar, guardias:registrar, tareas:gestionar, avisos:publicar, equipos:asignar, estructura:gestionar, usuarios:gestionar, auditoria:ver, tenant:configurar)
  - FINANZAS has 5 permissions (avisos:confirmar, auditoria:ver, liquidaciones:grilla, liquidaciones:calcular, liquidaciones:facturas)
  - NEXO has 0 permissions
  - Each permission has correct alcance value
- [x] 8.2 Write test that querying inactive roles returns no permissions

## 9. Integration Tests — End-to-End RBAC Flow

- [x] 9.1 Write E2E test: seed data verification (query roles, permissions, and RolPermiso entries match expected counts)
- [x] 9.2 Write E2E test: user with multiple roles gets union of permissions (e.g., user with PROFESOR + COORDINADOR has permissions from both)
- [x] 9.3 Write E2E test: protected endpoint returns 200 for user with required permission, 403 for user without
- [x] 9.4 Write E2E test: catalog endpoints are readable by any authenticated user
- [x] 9.5 Verify ALL tests pass with full suite: **249 passed, 1 skipped, 0 failures** ✅
