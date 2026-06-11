## ADDED Requirements

### Requirement: Cancel individual communication

The system SHALL provide an endpoint `PATCH /api/v1/comunicaciones/{id}/cancelar` that:

- Transitions a single `Comunicacion` record from `Pendiente` to `Cancelado`.
- Requires guard `comunicacion:enviar`.
- If the record is already in a terminal state (`Enviado`, `Error`, `Cancelado`), the endpoint SHALL return an error (409 Conflict).
- If the record is in `Enviando` state, the endpoint SHALL return an error (409 Conflict — already being sent).

#### Scenario: Cancel a Pendiente communication

- **WHEN** calling PATCH `/api/v1/comunicaciones/{id}/cancelar`
- **WHEN** the communication has `estado = 'Pendiente'`
- **THEN** the response SHALL return 200
- **THEN** the communication's `estado` SHALL be `'Cancelado'`

#### Scenario: Cancel already-sent communication returns 409

- **WHEN** calling PATCH `/api/v1/comunicaciones/{id}/cancelar`
- **WHEN** the communication has `estado = 'Enviado'`
- **THEN** the response SHALL return 409 Conflict

#### Scenario: Cancel communication in Enviando returns 409

- **WHEN** calling PATCH `/api/v1/comunicaciones/{id}/cancelar`
- **WHEN** the communication has `estado = 'Enviando'`
- **THEN** the response SHALL return 409 Conflict

#### Scenario: Cancel already-cancelled communication returns 409

- **WHEN** calling PATCH `/api/v1/comunicaciones/{id}/cancelar`
- **WHEN** the communication has `estado = 'Cancelado'`
- **THEN** the response SHALL return 409 Conflict

#### Scenario: Cancel non-existent communication

- **WHEN** calling PATCH `/api/v1/comunicaciones/{id}/cancelar`
- **WHEN** the `id` does not exist or belongs to a different tenant
- **THEN** the response SHALL return 404

#### Scenario: Cancel without comunicacion:enviar

- **WHEN** a user without `comunicacion:enviar` calls the cancel endpoint
- **THEN** the response SHALL be 403

#### Scenario: Cancel registers audit event

- **WHEN** a successful cancellation completes
- **THEN** an `AuditLog` entry SHALL be created with `accion = 'COMUNICACION_ENVIAR'`
- **THEN** the audit `detalle` SHALL include `comunicacion_id` and `estado_previo: 'Pendiente'`
