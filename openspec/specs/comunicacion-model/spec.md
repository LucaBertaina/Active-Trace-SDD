## ADDED Requirements

### Requirement: Comunicacion ORM model

The system SHALL define a `Comunicacion` SQLAlchemy ORM model with the following characteristics:

- Inherits from `TimeStampedMixin` (UUID PK, `created_at`, `updated_at`, `deleted_at` for soft delete) and `TenantScopedMixin` (`tenant_id` FK → `tenant.id`).
- Stores `enviado_por` as FK → `user.id` (who initiated the send, NOT the worker).
- Stores `materia_id` as FK → `materia.id` (academic context).
- Stores `lote_id` as UUID — groups batch sends from the same operation.
- Stores `destinatario` as encrypted text (String, AES-256/Fernet) — SHALL use the `encrypt_value` helper from C-02.
- Stores `asunto` as String (500 chars max) — already substituted text, no template placeholders.
- Stores `cuerpo` as Text — already substituted rich text content.
- Stores `estado` as Enum(String) — one of `Pendiente`, `Enviando`, `Enviado`, `Error`, `Cancelado`.
- Stores `error_msg` as nullable Text — error description if estado = Error.
- Stores `enviado_at` as nullable DateTime with timezone — set when estado transitions to Enviado.
- Stores `aprobado_por` as nullable FK → `user.id` — set when a user with `comunicacion:aprobar` approves.
- Stores `template_vars` as nullable JSONB — the template variables used for substitution (audit trail).

#### Scenario: Model creates with minimum required fields

- **WHEN** a new `Comunicacion` is instantiated with `tenant_id`, `enviado_por`, `materia_id`, `lote_id`, `destinatario` (encrypted), `asunto`, `cuerpo`, and `estado='Pendiente'`
- **THEN** the model SHALL have a valid UUID primary key auto-generated
- **THEN** `created_at` and `updated_at` SHALL be set to current timestamp
- **THEN** `deleted_at` SHALL be NULL
- **THEN** `error_msg`, `enviado_at`, `aprobado_por` SHALL be NULL

#### Scenario: Model encrypts destinatario at rest

- **WHEN** a `Comunicacion` record is created with a plaintext email address
- **THEN** the `destinatario` column in the database SHALL contain the encrypted value (not plaintext)
- **THEN** the `decrypt_value` helper SHALL be able to recover the original email

#### Scenario: Estado defaults to Pendiente

- **WHEN** creating a `Comunicacion` without explicitly setting `estado`
- **THEN** the server default SHALL be `'Pendiente'`

#### Scenario: Soft delete preserves record

- **WHEN** a `Comunicacion` record is deleted via the application
- **THEN** `deleted_at` SHALL be set to current timestamp
- **THEN** the record SHALL remain queryable with explicit `deleted_at IS NOT NULL` filter

### Requirement: EstadoEnum definition

The system SHALL define an enum `EstadoComunicacion` with the following values:

- `PENDIENTE = "Pendiente"` — queued, not yet dispatched
- `ENVIANDO = "Enviando"` — worker picked up, in progress
- `ENVIADO = "Enviado"` — successful delivery
- `ERROR = "Error"` — delivery failed
- `CANCELADO = "Cancelado"` — cancelled before dispatch

#### Scenario: Enum values are accessible

- **WHEN** referencing `EstadoComunicacion.PENDIENTE`
- **THEN** its value SHALL be `"Pendiente"`
- **WHEN** referencing `EstadoComunicacion.ENVIADO`
- **THEN** its value SHALL be `"Enviado"`

### Requirement: State machine validation

The system SHALL enforce state transitions for `Comunicacion.estado`:

| From | To | Allowed? |
|------|----|----------|
| Pendiente | Enviando | YES |
| Pendiente | Cancelado | YES |
| Enviando | Enviado | YES |
| Enviando | Error | YES |
| Enviado | *any* | NO |
| Error | *any* | NO |
| Cancelado | *any* | NO |

#### Scenario: Valid transition Pendiente → Enviando

- **WHEN** a Comunicacion in `Pendiente` state transitions to `Enviando`
- **THEN** the transition SHALL succeed without error

#### Scenario: Valid transition Pendiente → Cancelado

- **WHEN** a Comunicacion in `Pendiente` state transitions to `Cancelado`
- **THEN** the transition SHALL succeed without error

#### Scenario: Invalid transition Enviado → Pendiente

- **WHEN** attempting to transition a Comunicacion in `Enviado` state to `Pendiente`
- **THEN** the system SHALL raise a `ValueError` with a descriptive message

#### Scenario: Invalid transition Cancelado → Enviando

- **WHEN** attempting to transition a Comunicacion in `Cancelado` state to `Enviando`
- **THEN** the system SHALL raise a `ValueError` with a descriptive message

### Requirement: Tenant flag requiere_aprobacion_masiva

The `Tenant` model SHALL include a boolean column `requiere_aprobacion_masiva` (default `false`).

- When `true`: communications enqueued by users of this tenant stay in `Pendiente` until explicitly approved by a user with `comunicacion:aprobar`.
- When `false`: communications can transition to `Enviando` as soon as the worker picks them up.

#### Scenario: Tenant flag defaults to false

- **WHEN** a new `Tenant` is created without setting `requiere_aprobacion_masiva`
- **THEN** the value SHALL be `false`

#### Scenario: Tenant with approval enabled blocks automatic dispatch

- **WHEN** a communication is created for a tenant with `requiere_aprobacion_masiva = true`
- **THEN** the communication SHALL remain in `Pendiente` until `aprobado_por` is set

### Requirement: Migration 00N — comunicacion table

The system SHALL provide an Alembic migration that:

- Creates the `comunicacion` table with all required columns, FKs, and indexes.
- Adds `requiere_aprobacion_masiva` column to `tenant` table (default `false`).
- Creates indexes on `lote_id`, `estado`, `(tenant_id, estado)` for worker queries.
- Uses `sa.Enum('Pendiente', 'Enviando', 'Enviado', 'Error', 'Cancelado', name='estado_comunicacion')` for the estado column.

#### Scenario: Migration applies cleanly

- **WHEN** the migration is applied via `alembic upgrade head`
- **THEN** the `comunicacion` table SHALL exist with all columns
- **THEN** the `tenant` table SHALL have the new column `requiere_aprobacion_masiva`
- **WHEN** the migration is rolled back via `alembic downgrade -1`
- **THEN** the `comunicacion` table SHALL be removed
- **THEN** the `requiere_aprobacion_masiva` column SHALL be removed from `tenant`
