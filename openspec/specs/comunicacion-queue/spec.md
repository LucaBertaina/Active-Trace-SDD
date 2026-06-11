## ADDED Requirements

### Requirement: Enqueue mass communication

The system SHALL provide an enqueue endpoint at `POST /api/v1/comunicaciones/enviar` that:

- Accepts a `materia_id`, a list of `entrada_padron_ids[]`, `asunto_template`, `cuerpo_template`, and optional `template_vars_defaults`.
- For each `entrada_padron_id`: resolves the email from `EntradaPadron.email` (decrypts it).
- For each recipient: resolves template variables from `template_vars_defaults` merged with per-recipient data from `EntradaPadron` and `Materia`.
- Creates one `Comunicacion` record per recipient with `estado = 'Pendiente'` and `asunto`/`cuerpo` already substituted.
- Groups all created records under the same `lote_id` (UUID generated server-side).
- Requires guard `comunicacion:enviar`.
- Returns the `lote_id` and total count of messages enqueued.
- Registers audit event `COMUNICACION_ENVIAR` with `lote_id`, `cantidad`, `materia_id`.

#### Scenario: Successful enqueue of multiple recipients

- **WHEN** calling POST `/api/v1/comunicaciones/enviar` with:
  - `materia_id`: a valid materia UUID
  - `entrada_padron_ids`: `["uuid-1", "uuid-2", "uuid-3"]`
  - `asunto_template`: `"Recordatorio: {{alumno.nombre}}"`
  - `cuerpo_template`: `"Hola {{alumno.nombre}}, tenés actividades pendientes."`
- **THEN** the response SHALL return 201
- **THEN** the response SHALL contain a `lote_id` (UUID) and `cantidad: 3`
- **THEN** SHALL exist 3 `Comunicacion` records with the same `lote_id`
- **THEN** each record SHALL have `estado = 'Pendiente'`
- **THEN** each record SHALL have `asunto` and `cuerpo` with variables already substituted
- **THEN** each record SHALL have `destinatario` encrypted

#### Scenario: Enqueue with empty recipient list

- **WHEN** calling POST `/api/v1/comunicaciones/enviar` with an empty `entrada_padron_ids` array
- **THEN** the response SHALL return 422 (validation error)

#### Scenario: Enqueue with invalid entrada_padron_id

- **WHEN** one of the `entrada_padron_ids` does not exist or belongs to a different tenant
- **THEN** the response SHALL return 404
- **THEN** NO records SHALL be created (all-or-nothing within the batch)

#### Scenario: Enqueue requires comunicacion:enviar

- **WHEN** calling POST `/api/v1/comunicaciones/enviar` without `comunicacion:enviar` permission
- **THEN** the response SHALL be 403

#### Scenario: Enqueue registers audit event

- **WHEN** a successful enqueue completes
- **THEN** an `AuditLog` entry SHALL be created with `accion = 'COMUNICACION_ENVIAR'`
- **THEN** the audit `detalle` SHALL include `lote_id`, `cantidad`, and `materia_id`

#### Scenario: PROFESOR can only enqueue to own materia

- **WHEN** a user with role PROFESOR calls enqueue for a materia where they have NO active `Asignacion`
- **THEN** the response SHALL return 403
- **WHEN** the same user calls enqueue for a materia where they DO have an active `Asignacion`
- **THEN** the response SHALL return 201

#### Scenario: Template variables resolve from EntradaPadron

- **WHEN** the enqueue request does not provide `template_vars_defaults`
- **THEN** the system SHALL resolve `{{alumno.nombre}}` and `{{alumno.apellido}}` from the `EntradaPadron` record for each recipient

### Requirement: Lote tracking

The system SHALL track batch sends via `lote_id`:

- `lote_id` is a UUID generated server-side at enqueue time.
- All `Comunicacion` records from the same enqueue operation share the same `lote_id`.
- The system SHALL provide a query endpoint `GET /api/v1/comunicaciones/lotes` that lists unique `lote_id` values with aggregate stats (total, pendientes, enviados, errores, cancelados) scoped to the tenant.
- The system SHALL provide `GET /api/v1/comunicaciones/lotes/{lote_id}` that returns all communications for that `lote_id`.

#### Scenario: List lote aggregates

- **WHEN** calling GET `/api/v1/comunicaciones/lotes`
- **THEN** the response SHALL return a list of unique `lote_id` values for the current tenant
- **THEN** each entry SHALL include `total`, `pendientes`, `enviados`, `errores`, `cancelados` counts

#### Scenario: Get lote detail

- **WHEN** calling GET `/api/v1/comunicaciones/lotes/{lote_id}`
- **THEN** the response SHALL return all `Comunicacion` records for that `lote_id`
- **THEN** `destinatario` SHALL be ofuscated in the response
