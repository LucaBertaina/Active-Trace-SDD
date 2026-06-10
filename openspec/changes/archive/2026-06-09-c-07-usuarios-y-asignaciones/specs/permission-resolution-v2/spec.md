## ADDED Requirements

### Requirement: resolve_effective_permissions resolves from active assignments
The system SHALL update `resolve_effective_permissions()` to accept an optional `user_id: uuid.UUID` parameter. When `user_id` is provided, the function SHALL:
1. Query all `Asignacion` records for that user where the current date falls within the validity range (`desde <= today AND (hasta IS NULL OR hasta >= today)`) and `deleted_at IS NULL`
2. Extract the distinct `rol_id` values from those active assignments
3. Resolve permission codes via `RolPermisoRepository.get_permisos_by_roles()` using the role IDs/Nombres
4. Return the union set of permission codes
5. Cache the result in `request.state.permisos`

When only `roles: list[str]` is provided (legacy mode), the function SHALL behave exactly as before for backward compatibility.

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
- **THEN** the system resolves permissions from the `roles` list using legacy JSONB-based lookup

#### Scenario: No active assignments with roles falls back to legacy
- **WHEN** the user has no active assignments but legacy `roles` are provided (e.g. `["ADMIN"]`)
- **THEN** the system falls back to the legacy JSONB-based role resolution as a transitional measure, emitting a `DeprecationWarning`
- **NOTE**: This fallback exists to avoid breaking existing users during the migration to Asignaciones. It SHALL be removed once all users have Asignacion records.

#### Scenario: No active assignments and no roles returns empty
- **WHEN** the user has no active assignments AND no legacy roles
- **THEN** the result is an empty set `{}`

### Requirement: require_permission uses user_id-based resolution
The `require_permission()` dependency SHALL be updated to pass `current_user.id` to `resolve_effective_permissions()` instead of `current_user.roles`, leveraging the new assignment-based resolution.

#### Scenario: Endpoint uses new permission resolution
- **WHEN** `require_permission("calificaciones:importar")` is used on an endpoint
- **THEN** the dependency resolves permissions from the user's active assignments, not from `User.roles` JSONB
