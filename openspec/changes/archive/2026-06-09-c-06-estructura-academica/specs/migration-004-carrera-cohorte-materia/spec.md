## ADDED Requirements

### Requirement: Migration 004 SHALL create ENUM type estado_entidad

The system SHALL create a PostgreSQL ENUM type `estado_entidad` with values `'ACTIVA'` and `'INACTIVA'`.

#### Scenario: ENUM type is created
- **WHEN** migration 004 is applied
- **THEN** the `estado_entidad` ENUM type exists in the database

### Requirement: Migration 004 SHALL create carrera table

The system SHALL create a `carrera` table with:
- `id`: UUID, PK
- `tenant_id`: UUID, NOT NULL, FK → tenant(id)
- `codigo`: VARCHAR(20), NOT NULL
- `nombre`: VARCHAR(255), NOT NULL
- `estado`: estado_entidad, NOT NULL, default `'ACTIVA'`
- `created_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `updated_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `deleted_at`: TIMESTAMPTZ, nullable

The table SHALL have:
- PK constraint on `id`
- UNIQUE constraint on `(tenant_id, codigo)` named `uq_carrera_tenant_codigo`

#### Scenario: Carrera table exists after migration
- **WHEN** migration 004 is applied
- **THEN** the `carrera` table exists with all expected columns and constraints

### Requirement: Migration 004 SHALL create cohorte table

The system SHALL create a `cohorte` table with:
- `id`: UUID, PK
- `tenant_id`: UUID, NOT NULL, FK → tenant(id)
- `carrera_id`: UUID, NOT NULL, FK → carrera(id)
- `nombre`: VARCHAR(50), NOT NULL
- `anio`: INTEGER, NOT NULL
- `vig_desde`: DATE, NOT NULL
- `vig_hasta`: DATE, nullable
- `estado`: estado_entidad, NOT NULL, default `'ACTIVA'`
- `created_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `updated_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `deleted_at`: TIMESTAMPTZ, nullable

The table SHALL have:
- PK constraint on `id`
- UNIQUE constraint on `(tenant_id, carrera_id, nombre)` named `uq_cohorte_tenant_carrera_nombre`

#### Scenario: Cohorte table exists after migration
- **WHEN** migration 004 is applied
- **THEN** the `cohorte` table exists with all expected columns and constraints

### Requirement: Migration 004 SHALL create materia table

The system SHALL create a `materia` table with:
- `id`: UUID, PK
- `tenant_id`: UUID, NOT NULL, FK → tenant(id)
- `codigo`: VARCHAR(20), NOT NULL
- `nombre`: VARCHAR(255), NOT NULL
- `estado`: estado_entidad, NOT NULL, default `'ACTIVA'`
- `created_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `updated_at`: TIMESTAMPTZ, NOT NULL, default NOW()
- `deleted_at`: TIMESTAMPTZ, nullable

The table SHALL have:
- PK constraint on `id`
- UNIQUE constraint on `(tenant_id, codigo)` named `uq_materia_tenant_codigo`

#### Scenario: Materia table exists after migration
- **WHEN** migration 004 is applied
- **THEN** the `materia` table exists with all expected columns and constraints

### Requirement: Migration 004 SHALL be reversible (downgrade)

The migration SHALL implement `downgrade()` that drops all three tables and the ENUM type, in reverse order of creation.

#### Scenario: Downgrade drops all tables
- **WHEN** migration 004 is rolled back
- **THEN** the `materia`, `cohorte`, `carrera` tables and `estado_entidad` type are removed
