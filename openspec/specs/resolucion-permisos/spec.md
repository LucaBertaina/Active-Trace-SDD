# resolucion-permisos Specification

## Purpose
Resuelve los permisos efectivos de un usuario a partir de sus asignaciones activas (Asignacion → Rol → RolPermiso) o, en modo legacy, desde una lista de nombres de roles. Utilizada por `require_permission` para autorizar endpoints.
## Requirements
### Requirement: resolve_effective_permissions function
The system SHALL implement a function `resolve_effective_permissions(db, roles: list[str] | None = None, user_id: uuid.UUID | None = None, request) -> set[str]` that resolves effective permissions for a user.

When `user_id` is provided (preferred mode), the function SHALL:
1. Query all `Asignacion` records for that user where the current date falls within the validity range (`desde <= today AND (hasta IS NULL OR hasta >= today)`) and `deleted_at IS NULL`
2. Extract the distinct `rol_id` values from those active assignments
3. Resolve permission codes via `RolPermisoRepository.get_permisos_by_roles()` using the role IDs
4. Return the union set of permission codes
5. Cache the result in `request.state.permisos` for the duration of the request

When `roles: list[str]` is provided without `user_id` (legacy mode), the function SHALL:
1. Query `RolPermiso` joined with `Permiso` and `Rol` to find all permission codes for the given role names
2. Filter to only active roles (`Rol.is_active = true`) and active permissions (`Permiso.is_active = true`)
3. Return a `set[str]` of unique permission codes
4. Cache the result in `request.state.permisos`

When `user_id` is provided AND the user has no active assignments but legacy `roles` are available, the function SHALL emit a `DeprecationWarning` and fall back to legacy JSONB-based role resolution as a transitional measure. This fallback SHALL be removed once all users have Asignacion records.

#### Scenario: Single role resolution
- **WHEN** calling `resolve_effective_permissions` with `roles=["ALUMNO"]`
- **THEN** the result SHALL contain exactly `{"estado:ver", "evaluaciones:reservar", "avisos:confirmar"}`

#### Scenario: Multiple roles union
- **WHEN** calling `resolve_effective_permissions` with `roles=["PROFESOR", "COORDINADOR"]`
- **THEN** the result SHALL contain the UNION of PROFESOR and COORDINADOR permissions

#### Scenario: Inactive role returns no permissions
- **WHEN** a role has `is_active=false` and `resolve_effective_permissions` is called with that role name
- **THEN** the result SHALL NOT include permissions from that role

#### Scenario: Request-level caching
- **WHEN** calling `resolve_effective_permissions` twice within the same request with the same `roles`
- **THEN** only one database query SHALL be executed; the second call SHALL return cached results from `request.state.permisos`

#### Scenario: Empty roles list
- **WHEN** calling `resolve_effective_permissions` with `roles=[]`
- **THEN** the result SHALL be an empty set

#### Scenario: Permission resolution from active assignments
- **WHEN** `resolve_effective_permissions(db, user_id=user_uuid)` is called for a user with active PROFESOR assignment
- **THEN** the system returns a set including `calificaciones:importar` and other PROFESOR permissions

#### Scenario: Expired assignment does not grant permissions
- **WHEN** the user's only PROFESOR assignment has `hasta` before today
- **THEN** the system does NOT include PROFESOR permissions in the result

#### Scenario: Multiple roles merged
- **WHEN** the user has active PROFESOR and COORDINADOR assignments
- **THEN** the result includes the union of both roles' permissions

#### Scenario: Legacy mode via roles list
- **WHEN** `resolve_effective_permissions(db, roles=["ADMIN"])` is called (no user_id)
- **THEN** the system resolves permissions from the `roles` list using legacy RolPermiso lookup

#### Scenario: No active assignments with roles falls back to legacy
- **WHEN** the user has no active assignments but legacy `roles` are provided (e.g. `["ADMIN"]`)
- **THEN** the system falls back to the legacy RolPermiso-based role resolution as a transitional measure, emitting a `DeprecationWarning`
- **NOTE**: This fallback exists to avoid breaking existing users during the migration to Asignaciones. It SHALL be removed once all users have Asignacion records.

#### Scenario: No active assignments and no roles returns empty
- **WHEN** the user has no active assignments AND no legacy roles
- **THEN** the result is an empty set `{}`

### Requirement: check_permission helper
The system SHALL implement a helper `check_permission(permiso_codigo: str, permisos_efectivos: set[str]) -> bool` that checks whether a specific permission code is present in the effective permissions set.

#### Scenario: Permission exists
- **WHEN** calling `check_permission("calificaciones:importar", {"calificaciones:importar", "avisos:confirmar"})`
- **THEN** the result SHALL be `True`

#### Scenario: Permission does not exist
- **WHEN** calling `check_permission("calificaciones:importar", {"avisos:confirmar"})`
- **THEN** the result SHALL be `False`

