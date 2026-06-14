## ADDED Requirements

### Requirement: EstadoTarea enum

The system SHALL define an `EstadoTarea` enum in `app/models/enums.py` with values: `Pendiente`, `En progreso`, `Resuelta`, `Cancelada`.

#### Scenario: Enum values are accessible
- **WHEN** a module imports `EstadoTarea` from `app.models.enums`
- **THEN** the enum SHALL have members `PENDIENTE`, `EN_PROGRESO`, `RESUELTA`, `CANCELADA` with string values `"Pendiente"`, `"En progreso"`, `"Resuelta"`, `"Cancelada"`

### Requirement: Tarea ORM model

The system SHALL define a `Tarea` ORM model in `app/models/tarea.py` inheriting `Base`, `TimeStampedMixin`, and `TenantScopedMixin` with:

- `materia_id`: UUID nullable, FK → materia.id
- `asignado_a`: UUID NOT NULL, FK → user.id (who must resolve)
- `asignado_por`: UUID NOT NULL, FK → user.id (who assigns)
- `estado`: `EstadoTarea` enum with server default `Pendiente`
- `descripcion`: Text NOT NULL
- `contexto_id`: UUID nullable, generic reference to any domain entity (no FK constraint)

#### Scenario: Create a Tarea with all required fields
- **WHEN** a `Tarea` is created with `tenant_id`, `asignado_a`, `asignado_por`, `estado`, and `descripcion`
- **THEN** the record SHALL be persisted with a generated UUID PK, auto-set timestamps, and `deleted_at` = NULL

#### Scenario: Tarea soft delete
- **WHEN** a `Tarea` is soft-deleted via `deleted_at`
- **THEN** the `deleted_at` field SHALL be set to the current timestamp

#### Scenario: Tarea materia_id is nullable
- **WHEN** a `Tarea` is created without `materia_id`
- **THEN** the record SHALL be persisted with `materia_id` = NULL

#### Scenario: Tarea contexto_id is nullable
- **WHEN** a `Tarea` is created without `contexto_id`
- **THEN** the record SHALL be persisted with `contexto_id` = NULL

### Requirement: ComentarioTarea ORM model

The system SHALL define a `ComentarioTarea` ORM model in `app/models/tarea.py` inheriting `Base`, `TimeStampedMixin`, and `TenantScopedMixin` with:

- `tarea_id`: UUID NOT NULL, FK → tarea.id
- `autor_id`: UUID NOT NULL, FK → user.id
- `texto`: Text NOT NULL

#### Scenario: Create a ComentarioTarea
- **WHEN** a `ComentarioTarea` is created with `tenant_id`, `tarea_id`, `autor_id`, and `texto`
- **THEN** the record SHALL be persisted with a generated UUID PK and auto-set timestamps

#### Scenario: ComentarioTarea is append-only
- **WHEN** a `ComentarioTarea` record is created
- **THEN** there SHALL be no update or hard delete operations available through the repository

### Requirement: Audit constants

The system SHALL define the following audit action constants in `app/services/audit_service.py`:

- `AUDIT_TAREA_CREAR = "TAREA_CREAR"`
- `AUDIT_TAREA_ACTUALIZAR_ESTADO = "TAREA_ACTUALIZAR_ESTADO"`
- `AUDIT_TAREA_COMENTAR = "TAREA_COMENTAR"`
- `AUDIT_TAREA_DELEGAR = "TAREA_DELEGAR"`

#### Scenario: Audit constants are importable
- **WHEN** a module imports from `app.services.audit_service`
- **THEN** the four `AUDIT_TAREA_*` constants SHALL be available

### Requirement: Alembic migration 013

The system SHALL provide an Alembic migration `013_add_tarea_and_comentario_tarea.py` that:

- Revises: `a3b4c5d6e7f8`
- Creates enum type `estado_tarea`
- Creates table `tarea` with all columns and FKs (tenant, materia, user x2)
- Creates table `comentario_tarea` with all columns and FKs (tenant, tarea, user)
- Creates indexes on `tarea`: `(tenant_id, deleted_at, estado)`, `(tenant_id, deleted_at, asignado_a)`, `(tenant_id, deleted_at, materia_id)`
- Creates index on `comentario_tarea`: `(tarea_id)`
- Downgrade drops both tables and enum type

#### Scenario: Migration applies cleanly
- **WHEN** the migration `013_add_tarea_and_comentario_tarea` is applied
- **THEN** both tables and the enum type SHALL exist in the database

#### Scenario: Migration rolls back cleanly
- **WHEN** the migration is rolled back via `alembic downgrade -1`
- **THEN** both tables and the enum type SHALL be removed
