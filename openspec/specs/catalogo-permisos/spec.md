# catalogo-permisos Specification

## Purpose
TBD - created by archiving change rbac-permisos-finos. Update Purpose after archive.
## Requirements
### Requirement: Modelo Permiso ORM
The system SHALL define a `Permiso` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `codigo`: String(50), unique, NOT NULL, format `"modulo:accion"` (e.g., `"calificaciones:importar"`)
- `modulo`: String(30), NOT NULL, the module name (e.g., `"calificaciones"`, `"atrasados"`)
- `accion`: String(30), NOT NULL, the action name (e.g., `"importar"`, `"ver"`)
- `descripcion`: String(255), NOT NULL, human-readable description
- `is_active`: Boolean, NOT NULL, default `true`

The model SHALL NOT inherit `TenantScopedMixin`.

#### Scenario: Permiso model fields
- **WHEN** the system creates a `Permiso` instance with `codigo`, `modulo`, `accion`, and `descripcion`
- **THEN** all fields are persisted correctly

#### Scenario: Permission code must be unique
- **WHEN** attempting to create a second `Permiso` with the same `codigo`
- **THEN** the database raises an integrity constraint violation

### Requirement: Seed data — todos los permisos de la matriz
The system SHALL seed all permissions derived from the capability matrix in `03_actores_y_roles.md` §3.3. The complete list of seeded permissions:

| codigo | modulo | accion | descripcion |
|--------|--------|--------|-------------|
| estado:ver | estado | ver | Ver estado académico propio |
| evaluaciones:reservar | evaluaciones | reservar | Reservar instancia de evaluación |
| avisos:confirmar | avisos | confirmar | Confirmar avisos (acknowledgment) |
| calificaciones:importar | calificaciones | importar | Importar calificaciones |
| atrasados:ver | atrasados | ver | Ver alumnos atrasados |
| correccion:detectar | correccion | detectar | Detectar entregas sin corregir |
| comunicacion:enviar | comunicacion | enviar | Enviar comunicaciones a alumnos |
| comunicacion:aprobar | comunicacion | aprobar | Aprobar comunicaciones masivas |
| encuentros:gestionar | encuentros | gestionar | Gestionar encuentros |
| guardias:registrar | guardias | registrar | Registrar guardias |
| tareas:gestionar | tareas | gestionar | Gestionar tareas internas |
| avisos:publicar | avisos | publicar | Publicar avisos |
| equipos:asignar | equipos | asignar | Gestionar equipos docentes |
| estructura:gestionar | estructura | gestionar | Gestionar estructura académica |
| usuarios:gestionar | usuarios | gestionar | Gestionar usuarios del tenant |
| auditoria:consultar | auditoria | consultar | Consultar el registro de auditoría |
| liquidaciones:grilla | liquidaciones | grilla | Operar grilla salarial |
| liquidaciones:calcular | liquidaciones | calcular | Calcular / cerrar liquidaciones |
| liquidaciones:facturas | liquidaciones | facturas | Gestionar facturas |
| impersonacion:usar | impersonacion | usar | Usar la funcionalidad de impersonación |
| tenant:configurar | tenant | configurar | Configurar el tenant |

#### Scenario: All seed permissions exist
- **WHEN** querying all active permissions
- **THEN** the result SHALL contain exactly 21 permissions matching the list above

### Requirement: GET /api/v1/permisos — listar permisos
The system SHALL provide a `GET /api/v1/permisos` endpoint that returns all active permissions.

#### Scenario: List all permissions
- **WHEN** an authenticated user calls `GET /api/v1/permisos`
- **THEN** the response SHALL return a JSON array with all active permissions, each containing `id`, `codigo`, `modulo`, `accion`, `descripcion`
- **THEN** the response SHALL have status 200

#### Scenario: Filter by module
- **WHEN** an authenticated user calls `GET /api/v1/permisos?modulo=calificaciones`
- **THEN** the response SHALL contain only permissions with `modulo` equal to `"calificaciones"`

