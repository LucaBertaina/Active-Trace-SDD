## ADDED Requirements

### Requirement: Approve communication lote

The system SHALL provide an endpoint `PATCH /api/v1/comunicaciones/lotes/{lote_id}/aprobar` that:

- Transitions all `Comunicacion` records in the lote that are in `Pendiente` state to `Enviando`.
- Ignores records already in any other state (idempotent — safe to call multiple times).
- Requires guard `comunicacion:aprobar`.
- Sets `aprobado_por` to the current user's UUID on all affected records.
- Returns count of records approved.
- Registers audit event `COMUNICACION_APROBAR` with `lote_id`, `aprobados`.

#### Scenario: Approve entire lote

- **WHEN** calling PATCH `/api/v1/comunicaciones/lotes/{lote_id}/aprobar`
- **THEN** ALL `Comunicacion` records in the lote with `estado = 'Pendiente'` SHALL transition to `'Enviando'`
- **THEN** each record SHALL have `aprobado_por` set to the current user's UUID
- **THEN** the response SHALL return `{"aprobados": <count>}`
- **THEN** an `AuditLog` entry SHALL be created with `accion = 'COMUNICACION_APROBAR'`

#### Scenario: Approve is idempotent

- **WHEN** calling PATCH `/api/v1/comunicaciones/lotes/{lote_id}/aprobar` twice
- **THEN** the first call SHALL approve all pending records
- **THEN** the second call SHALL return `aprobados: 0` (no records to approve)
- **THEN** the second call SHALL NOT change any existing states

#### Scenario: Approve lote without comunicacion:aprobar

- **WHEN** a user without `comunicacion:aprobar` calls the approve endpoint
- **THEN** the response SHALL be 403

#### Scenario: Approve non-existent lote

- **WHEN** calling approve with a `lote_id` that does not exist or belongs to a different tenant
- **THEN** the response SHALL return 404

### Requirement: Reject communication lote

The system SHALL provide an endpoint `PATCH /api/v1/comunicaciones/lotes/{lote_id}/rechazar` that:

- Transitions all `Comunicacion` records in the lote that are in `Pendiente` state to `Cancelado`.
- Ignores records already in any other state (idempotent).
- Requires guard `comunicacion:aprobar`.
- Returns count of records rejected.
- Registers audit event `COMUNICACION_RECHAZAR` with `lote_id`, `rechazados`.

#### Scenario: Reject entire lote

- **WHEN** calling PATCH `/api/v1/comunicaciones/lotes/{lote_id}/rechazar`
- **THEN** ALL `Comunicacion` records in the lote with `estado = 'Pendiente'` SHALL transition to `'Cancelado'`
- **THEN** the response SHALL return `{"rechazados": <count>}`
- **THEN** an `AuditLog` entry SHALL be created with `accion = 'COMUNICACION_RECHAZAR'`

#### Scenario: Reject is idempotent

- **WHEN** calling PATCH `/api/v1/comunicaciones/lotes/{lote_id}/rechazar` twice
- **THEN** the second call SHALL return `rechazados: 0`

### Requirement: Approval scoping

- `comunicacion:aprobar` SHALL be grantable to COORDINADOR and ADMIN roles.
- The approver SHALL be able to approve/reject ANY lote within their tenant (no scope propio for approval — it's a supervisory action).

#### Scenario: COORDINADOR can approve any lote in tenant

- **WHEN** a user with role COORDINADOR calls approve for a lote created by a different user
- **THEN** the approval SHALL succeed (no scope restriction for approval)

#### Scenario: PROFESOR without aprobar permission cannot approve

- **WHEN** a user with only `comunicacion:enviar` (and not `comunicacion:aprobar`) calls the approve endpoint
- **THEN** the response SHALL be 403

### Requirement: Configurable approval via tenant flag

When `Tenant.requiere_aprobacion_masiva = true`:

- Enqueued messages stay in `Pendiente` and are NOT picked up by the worker until `aprobado_por` is set.
- The approve endpoint SHALL be the only way to transition them to `Enviando`.
- The reject endpoint SHALL be the only way to transition them to `Cancelado` (besides individual cancel).

#### Scenario: Approval bypass not possible when requerido

- **WHEN** `requiere_aprobacion_masiva = true`
- **WHEN** a message is in `Pendiente` without `aprobado_por`
- **THEN** the worker SHALL NOT pick it up
- **THEN** the cancel endpoint SHALL still work (user can cancel before approval)
