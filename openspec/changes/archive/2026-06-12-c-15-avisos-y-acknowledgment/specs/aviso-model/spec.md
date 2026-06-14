## ADDED Requirements

### Requirement: AlcanceAviso enum definition

The system SHALL define an enum `AlcanceAviso` with the following values:

- `GLOBAL = "Global"` — visible to all users in the tenant
- `POR_MATERIA = "PorMateria"` — visible only to users associated with the specified materia
- `POR_COHORTE = "PorCohorte"` — visible only to users associated with the specified cohorte
- `POR_ROL = "PorRol"` — visible to users whose role matches `rol_destino`

#### Scenario: Enum values are accessible

- **WHEN** referencing `AlcanceAviso.GLOBAL`
- **THEN** its value SHALL be `"Global"`
- **WHEN** referencing `AlcanceAviso.POR_MATERIA`
- **THEN** its value SHALL be `"PorMateria"`

### Requirement: SeveridadAviso enum definition

The system SHALL define an enum `SeveridadAviso` with the following values:

- `INFO = "Info"` — informative notice
- `ADVERTENCIA = "Advertencia"` — warning
- `CRITICO = "Critico"` — critical/urgent notice

#### Scenario: Enum values are accessible

- **WHEN** referencing `SeveridadAviso.INFO`
- **THEN** its value SHALL be `"Info"`
- **WHEN** referencing `SeveridadAviso.CRITICO`
- **THEN** its value SHALL be `"Critico"`

### Requirement: Aviso ORM model

The system SHALL define an `Aviso` SQLAlchemy ORM model with the following characteristics:

- Inherits from `TimeStampedMixin` (UUID PK, `created_at`, `updated_at`, `deleted_at` for soft delete) and `TenantScopedMixin` (`tenant_id` FK → `tenant.id`).
- Stores `alcance` as Enum(String) — one of `Global`, `PorMateria`, `PorCohorte`, `PorRol`.
- Stores `materia_id` as nullable FK → `materia.id` — set when alcance = PorMateria.
- Stores `cohorte_id` as nullable FK → `cohorte.id` — set when alcance = PorCohorte.
- Stores `rol_destino` as nullable String(100) — comma-separated role names; NULL means all roles.
- Stores `severidad` as Enum(String) — one of `Info`, `Advertencia`, `Critico`.
- Stores `titulo` as String(300) — the notice title.
- Stores `cuerpo` as Text — rich text body content.
- Stores `inicio_en` as DateTime with timezone — from when the notice is visible.
- Stores `fin_en` as nullable DateTime with timezone — until when the notice is visible.
- Stores `orden` as Integer — presentation priority (lower = higher).
- Stores `activo` as Boolean — manually toggle visibility without soft-delete.
- Stores `publicado_por` as FK → `user.id` — who published the notice.
- Stores `requiere_ack` as Boolean — whether the notice requires acknowledgment.

#### Scenario: Model creates with minimum required fields

- **WHEN** a new `Aviso` is instantiated with `tenant_id`, `alcance`, `severidad`, `titulo`, `cuerpo`, `inicio_en`, `orden`, `publicado_por`, and `requiere_ack`
- **THEN** the model SHALL have a valid UUID primary key auto-generated
- **THEN** `created_at` and `updated_at` SHALL be set to current timestamp
- **THEN** `deleted_at` SHALL be NULL
- **THEN** `materia_id`, `cohorte_id`, `rol_destino`, `fin_en` SHALL be NULL
- **THEN** `activo` SHALL default to `True`
- **THEN** `orden` SHALL default to `0`

#### Scenario: Soft delete preserves record

- **WHEN** an `Aviso` record is deleted via the application
- **THEN** `deleted_at` SHALL be set to current timestamp
- **THEN** the record SHALL remain queryable with explicit `deleted_at IS NOT NULL` filter

### Requirement: AcknowledgmentAviso ORM model

The system SHALL define an `AcknowledgmentAviso` SQLAlchemy ORM model with the following characteristics:

- Inherits from `TimeStampedMixin` (UUID PK, `created_at`, `updated_at`, `deleted_at`).
- Does NOT inherit `TenantScopedMixin` — tenant is derived from the parent `Aviso`.
- Stores `aviso_id` as FK → `aviso.id` — the acknowledged notice.
- Stores `usuario_id` as FK → `user.id` — the user who confirmed.
- Stores `confirmado_at` as DateTime with timezone — timestamp of confirmation.
- Has a unique constraint on `(aviso_id, usuario_id)` to prevent duplicate confirmations.

#### Scenario: Model creates with required fields

- **WHEN** a new `AcknowledgmentAviso` is instantiated with `aviso_id`, `usuario_id`, and `confirmado_at`
- **THEN** the model SHALL have a valid UUID primary key auto-generated
- **THEN** `created_at` and `updated_at` SHALL be set to current timestamp

#### Scenario: Duplicate acknowledgment is prevented

- **WHEN** attempting to create a second `AcknowledgmentAviso` with the same `aviso_id` and `usuario_id`
- **THEN** the database SHALL raise an integrity error due to the unique constraint

### Requirement: Audit constants

The system SHALL add the following constants to `app/services/audit_service.py`:

- `AUDIT_AVISO_PUBLICAR = "AVISO_PUBLICAR"` — when a notice is published/updated.
- `AUDIT_AVISO_CONFIRMAR = "AVISO_CONFIRMAR"` — when a user confirms a notice.

#### Scenario: Audit constants are importable

- **WHEN** importing `AUDIT_AVISO_PUBLICAR` from `app.services.audit_service`
- **THEN** its value SHALL be `"AVISO_PUBLICAR"`
- **WHEN** importing `AUDIT_AVISO_CONFIRMAR` from `app.services.audit_service`
- **THEN** its value SHALL be `"AVISO_CONFIRMAR"`

### Requirement: Migration 012 — aviso and acknowledgment_aviso tables

The system SHALL provide an Alembic migration that:

- Revision identifier: `012_add_aviso_and_acknowledgment_aviso`
- Down revision: `8724d736fd08` (migration 011)
- Creates PostgreSQL enum types `alcance_aviso` and `severidad_aviso`.
- Creates the `aviso` table with all required columns, FKs, and indexes.
- Creates the `acknowledgment_aviso` table with FKs and unique constraint.
- Creates indexes:
  - `ix_aviso_tenant_activo_vigencia` on `(tenant_id, activo, deleted_at, inicio_en, fin_en)` for the visibility query.
  - `ix_aviso_alcance` on `(alcance, tenant_id)` for alcance filtering.
  - `ix_acknowledgment_aviso_aviso` on `aviso_id` for lookup by notice.
  - `ix_acknowledgment_aviso_usuario` on `usuario_id` for lookup by user.
- Uses `server_default=text('true')` for `activo` column.
- Uses `server_default=text('0')` for `orden` column.

#### Scenario: Migration applies cleanly

- **WHEN** the migration is applied via `alembic upgrade head`
- **THEN** the `aviso` table SHALL exist with all columns
- **THEN** the `acknowledgment_aviso` table SHALL exist with all columns
- **THEN** the enum types `alcance_aviso` and `severidad_aviso` SHALL exist
- **WHEN** the migration is rolled back via `alembic downgrade -1`
- **THEN** the `aviso` table SHALL be removed
- **THEN** the `acknowledgment_aviso` table SHALL be removed
- **THEN** the enum types SHALL be removed
