## ADDED Requirements

### Requirement: resolve_effective_permissions function
The system SHALL implement a function `resolve_effective_permissions(db, roles: list[str], request) -> set[str]` that:

1. Takes a database session, a list of role names (from `CurrentUser.roles`), and the FastAPI `Request` object
2. Queries `RolPermiso` joined with `Permiso` and `Rol` to find all permission codes for the given roles
3. Filters to only active roles (`Rol.is_active = true`) and active permissions (`Permiso.is_active = true`)
4. Returns a `set[str]` of unique permission codes (e.g., `{"avisos:confirmar", "calificaciones:importar"}`)
5. Caches the result in `request.state.permisos` for the duration of the request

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

### Requirement: check_permission helper
The system SHALL implement a helper `check_permission(permiso_codigo: str, permisos_efectivos: set[str]) -> bool` that checks whether a specific permission code is present in the effective permissions set.

#### Scenario: Permission exists
- **WHEN** calling `check_permission("calificaciones:importar", {"calificaciones:importar", "avisos:confirmar"})`
- **THEN** the result SHALL be `True`

#### Scenario: Permission does not exist
- **WHEN** calling `check_permission("calificaciones:importar", {"avisos:confirmar"})`
- **THEN** the result SHALL be `False`

### Requirement: Resolution ignores alcance
In C-04, the `alcance` field (`propio` / `global`) SHALL NOT affect permission resolution. All assigned permissions are returned regardless of alcance. The alcance SHALL be enforced starting from C-07.

#### Scenario: Alcance is not enforced
- **WHEN** resolving permissions for PROFESOR (who has `calificaciones:importar` with `alcance='propio'`)
- **THEN** `calificaciones:importar` SHALL be included in the effective permissions set, even though alcance is 'propio'
