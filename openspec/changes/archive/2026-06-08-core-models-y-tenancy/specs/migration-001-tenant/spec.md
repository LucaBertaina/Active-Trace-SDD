## ADDED Requirements

### Requirement: Migración 001 crea tabla tenant

El sistema SHALL proveer una migración Alembic (revision ID: `001`) que cree la tabla `tenant` con la siguiente estructura:

- `id`: UUID, NOT NULL, primary key
- `name`: VARCHAR(255), NOT NULL
- `slug`: VARCHAR(100), NOT NULL, unique constraint
- `settings`: JSONB, NOT NULL, default `'{}'::jsonb`
- `is_active`: BOOLEAN, NOT NULL, default `TRUE`
- `created_at`: TIMESTAMPTZ, NOT NULL, default `NOW()`
- `updated_at`: TIMESTAMPTZ, NOT NULL, default `NOW()`
- `deleted_at`: TIMESTAMPTZ, nullable

#### Scenario: Migration 001 se aplica correctamente

- **WHEN** `alembic upgrade head` se ejecuta desde una base de datos vacía
- **THEN** la tabla `tenant` existe con todas las columnas especificadas

#### Scenario: Rollback de migration 001 funciona

- **WHEN** `alembic downgrade -1` se ejecuta después de aplicar la migración
- **THEN** la tabla `tenant` ya no existe

### Requirement: Slug tiene unique constraint

La migración SHALL crear un índice único sobre la columna `slug` para garantizar unicidad global.

#### Scenario: Unique constraint en slug

- **WHEN** se inspecciona la tabla `tenant` en PostgreSQL
- **THEN** existe un unique constraint llamado `uq_tenant_slug` sobre la columna `slug`

### Requirement: La migración usa engine async

La migración SHALL ser compatible con el engine async de Alembic configurado en `env.py` (ya configurado en C-01).

#### Scenario: Migración usa upgrade/downgrade async estándar

- **WHEN** se revisa el código de la migración
- **THEN** usa `op.create_table` y `op.drop_table` de Alembic (sync operations dentro de `run_async_migrations`)
