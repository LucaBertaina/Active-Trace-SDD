# matriz-rol-permiso Specification

## Purpose
TBD - created by archiving change rbac-permisos-finos. Update Purpose after archive.
## Requirements
### Requirement: Modelo RolPermiso ORM
The system SHALL define a `RolPermiso` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `rol_id`: UUID, FK → `rol.id`, NOT NULL
- `permiso_id`: UUID, FK → `permiso.id`, NOT NULL
- `alcance`: String(10), NOT NULL, check constraint `IN ('propio', 'global')`

The model SHALL have a `UNIQUE(rol_id, permiso_id)` constraint to prevent duplicate assignments.

The model SHALL NOT inherit `TenantScopedMixin`.

#### Scenario: RolPermiso model fields
- **WHEN** the system creates a `RolPermiso` instance linking a role and a permission with `alcance='global'`
- **THEN** all fields are persisted correctly

#### Scenario: Duplicate role-permission assignment is rejected
- **WHEN** attempting to create a second `RolPermiso` with the same `rol_id` and `permiso_id`
- **THEN** the database raises an integrity constraint violation

#### Scenario: Invalid alcance value is rejected
- **WHEN** attempting to create a `RolPermiso` with `alcance='local'` (not 'propio' or 'global')
- **THEN** the database raises a check constraint violation

### Requirement: Seed data — matriz completa de §3.3
The system SHALL seed the complete role-permission matrix from `03_actores_y_roles.md` §3.3.

The mapping SHALL be:

| Permiso | ALUMNO | TUTOR | PROFESOR | COORDINADOR | ADMIN | FINANZAS |
|---------|--------|-------|----------|-------------|-------|----------|
| estado:ver | global | — | — | — | — | — |
| evaluaciones:reservar | global | — | — | — | — | — |
| avisos:confirmar | global | global | global | global | global | global |
| calificaciones:importar | — | — | propio | global | global | — |
| atrasados:ver | — | global | propio | global | global | — |
| correccion:detectar | — | global | propio | global | global | — |
| comunicacion:enviar | — | — | propio | global | global | — |
| comunicacion:aprobar | — | — | — | global | global | — |
| encuentros:gestionar | — | global | propio | global | global | — |
| guardias:registrar | — | propio | propio | global | global | — |
| tareas:gestionar | — | — | propio | global | global | — |
| avisos:publicar | — | — | — | global | global | — |
| equipos:asignar | — | — | — | global | global | — |
| estructura:gestionar | — | — | — | — | global | — |
| usuarios:gestionar | — | — | — | — | global | — |
| auditoria:ver | — | — | — | propio | global | global |
| liquidaciones:grilla | — | — | — | — | — | global |
| liquidaciones:calcular | — | — | — | — | — | global |
| liquidaciones:facturas | — | — | — | — | — | global |
| tenant:configurar | — | — | — | — | global | — |

(`—` = no se inserta registro en RolPermiso para ese par)

#### Scenario: ALUMNO has correct permissions
- **WHEN** querying `RolPermiso` for ALUMNO
- **THEN** the result SHALL contain exactly 3 permissions: `estado:ver`, `evaluaciones:reservar`, `avisos:confirmar`

#### Scenario: PROFESOR has correct permissions with alcance
- **WHEN** querying `RolPermiso` for PROFESOR
- **THEN** the result SHALL contain 7 permissions, each with `alcance='propio'` (except those that are global)

#### Scenario: ADMIN has all administrative permissions
- **WHEN** querying `RolPermiso` for ADMIN
- **THEN** the result SHALL contain 14 permissions (all modules except liquidaciones and estado/evaluaciones), all with `alcance='global'`

#### Scenario: FINANZAS has liquidaciones permissions
- **WHEN** querying `RolPermiso` for FINANZAS
- **THEN** the result SHALL contain exactly 4 permissions: `avisos:confirmar`, `auditoria:ver`, `liquidaciones:grilla`, `liquidaciones:calcular`, `liquidaciones:facturas`, all with `alcance='global'`

#### Scenario: NEXO has zero permissions
- **WHEN** querying `RolPermiso` for NEXO
- **THEN** the result SHALL be empty

### Requirement: GET /api/v1/roles/{id}/permisos — permisos de un rol
The system SHALL provide a `GET /api/v1/roles/{id}/permisos` endpoint that returns the permissions assigned to a specific role.

#### Scenario: Get permissions by role ID
- **WHEN** an authenticated user calls `GET /api/v1/roles/{id}/permisos` with a valid role UUID
- **THEN** the response SHALL return a JSON array of permissions, each containing `id`, `codigo`, `modulo`, `accion`, `descripcion`, and `alcance`

#### Scenario: Role not found returns 404
- **WHEN** an authenticated user calls `GET /api/v1/roles/{id}/permisos` with a non-existent UUID
- **THEN** the response SHALL have status 404

