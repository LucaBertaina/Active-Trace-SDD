## ADDED Requirements

### Requirement: require_permission dependency factory
The system SHALL implement a FastAPI dependency factory `require_permission(permiso_codigo: str) -> Callable` that:

1. Accepts a permission code string (e.g., `"calificaciones:importar"`)
2. Returns a FastAPI dependency function
3. The dependency SHALL:
   - Resolve `CurrentUser` via `get_current_user`
   - Obtain a DB session via `get_db`
   - Call `resolve_effective_permissions(db, current_user.roles, request)` to get the user's effective permissions
   - Call `check_permission(permiso_codigo, permisos_efectivos)` to verify access
   - If the user lacks the permission, raise `HTTPException(status_code=403, detail="Forbidden")`
   - If the user has the permission, return `None` (allowing the endpoint handler to execute)

#### Scenario: User with permission gets access
- **WHEN** an authenticated user with a role that has `calificaciones:importar` calls an endpoint protected by `Depends(require_permission("calificaciones:importar"))`
- **THEN** the request SHALL proceed to the endpoint handler (status 200)

#### Scenario: User without permission gets 403
- **WHEN** an authenticated user whose roles do NOT include `calificaciones:importar` calls an endpoint protected by `Depends(require_permission("calificaciones:importar"))`
- **THEN** the response SHALL have status 403 with `detail="Forbidden"`
- **THEN** the response body SHALL NOT include the endpoint's data

#### Scenario: Unauthenticated user gets 401 (before permission check)
- **WHEN** a request without a valid Bearer token calls an endpoint protected by `require_permission`
- **THEN** the response SHALL have status 401 (from `get_current_user` before the permission check runs)

#### Scenario: Multiple permission guards on same endpoint
- **WHEN** an endpoint uses `Depends(require_permission("permiso_a"))` and `Depends(require_permission("permiso_b"))`
- **THEN** both checks SHALL be enforced; if the user lacks either, the response SHALL be 403
- **THEN** the effective permissions SHALL be resolved only once (via request-level cache)

### Requirement: Fail-closed behavior
The system SHALL be fail-closed: any endpoint protected by `require_permission` SHALL deny access unless the user has the exact permission required. There SHALL be no implicit "superuser" or "admin" bypass.

#### Scenario: No implicit admin bypass
- **WHEN** a user with role ADMIN calls an endpoint protected by `require_permission("liquidaciones:calcular")`
- **THEN** the result SHALL be 403 because ADMIN does not have `liquidaciones:calcular` (only FINANZAS does)

### Requirement: Permission resolution uses request-level cache
The `require_permission` dependency SHALL use the request-level cache in `request.state.permisos` to avoid redundant database queries when multiple permission guards are present on the same request or when the same permission is checked in nested dependencies.

#### Scenario: Single DB query per request
- **WHEN** a single request triggers two different `require_permission` calls (e.g., two endpoints or a nested router)
- **THEN** exactly one query to `RolPermiso` SHALL be executed
- **THEN** the second permission check SHALL use the cached result from `request.state.permisos`

### Requirement: Extensibility for C-07
The `require_permission` factory SHALL be designed such that in C-07 it can be extended to:
- Accept an optional `user_id` parameter to check permissions for another user (impersonation)
- Resolve permissions from `Asignacion` models with temporal validity instead of `User.roles` JSONB
- Enforce `alcance` (`propio` vs `global`) by verifying the resource owner against the current user

#### Scenario: Future extensibility contract
- **WHEN** the system evolves to C-07
- **THEN** the `require_permission` function signature SHALL remain compatible: `require_permission(permiso_codigo, *, user_id=None)`
- **THEN** the resolution logic SHALL be swappable via a strategy or configuration without changing the guard interface
