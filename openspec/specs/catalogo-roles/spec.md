# catalogo-roles Specification

## Purpose
TBD - created by archiving change rbac-permisos-finos. Update Purpose after archive.
## Requirements
### Requirement: Modelo Rol ORM
The system SHALL define a `Rol` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `nombre`: String(20), unique, NOT NULL, uppercase role name (e.g., `"ALUMNO"`, `"PROFESOR"`)
- `descripcion`: String(255), NOT NULL, human-readable description
- `is_active`: Boolean, NOT NULL, default `true`

The model SHALL NOT inherit `TenantScopedMixin` — the role catalog is shared across all tenants.

#### Scenario: Rol model fields
- **WHEN** the system creates a `Rol` instance with `nombre`, `descripcion`, and `is_active`
- **THEN** all fields are persisted correctly with a UUID primary key and timestamps

#### Scenario: Role name must be unique
- **WHEN** attempting to create a second `Rol` with the same `nombre`
- **THEN** the database raises an integrity constraint violation

### Requirement: Seed data — 7 roles del dominio
The system SHALL seed the following roles on migration 003:

| nombre | descripcion |
|--------|-------------|
| ALUMNO | Estudiante que cursa materias |
| TUTOR | Auxiliar / ayudante de cátedra |
| PROFESOR | Docente a cargo de una o más comisiones |
| COORDINADOR | Responsable de un conjunto de materias o de una cohorte |
| NEXO | Rol de articulación / enlace transversal |
| ADMIN | Administrador del sistema dentro del tenant |
| FINANZAS | Responsable de liquidaciones y honorarios |

#### Scenario: All seed roles exist
- **WHEN** querying all active roles
- **THEN** the result SHALL contain exactly the 7 roles listed above

#### Scenario: NEXO role is created without permissions
- **WHEN** checking the seed data for NEXO
- **THEN** the role SHALL exist but SHALL have zero associated permissions in `RolPermiso`

### Requirement: GET /api/v1/roles — listar roles
The system SHALL provide a `GET /api/v1/roles` endpoint that returns all active roles.

#### Scenario: List all roles
- **WHEN** an authenticated user calls `GET /api/v1/roles`
- **THEN** the response SHALL return a JSON array with all active roles, each containing `id`, `nombre`, `descripcion`
- **THEN** the response SHALL have status 200

#### Scenario: Unauthenticated request returns 401
- **WHEN** a request without a valid Bearer token calls `GET /api/v1/roles`
- **THEN** the response SHALL have status 401

### Requirement: GET /api/v1/roles/{id} — detalle de rol
The system SHALL provide a `GET /api/v1/roles/{id}` endpoint that returns a single role with its associated permissions.

#### Scenario: Get role with permissions
- **WHEN** an authenticated user calls `GET /api/v1/roles/{id}` with a valid role UUID
- **THEN** the response SHALL include `id`, `nombre`, `descripcion`, and a `permisos` array with the permission codes assigned to that role
- **THEN** the response SHALL have status 200

#### Scenario: Role not found returns 404
- **WHEN** an authenticated user calls `GET /api/v1/roles/{id}` with a non-existent UUID
- **THEN** the response SHALL have status 404

