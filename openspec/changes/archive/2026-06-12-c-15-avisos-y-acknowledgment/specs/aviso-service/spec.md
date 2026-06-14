## ADDED Requirements

### Requirement: AvisoService — publish aviso

The system SHALL provide an `AvisoService` with a `publicar()` method that:

- Receives validated data (alcance, severidad, titulo, cuerpo, inicio_en, fin_en, orden, activo, requiere_ack, materia_id, cohorte_id, rol_destino).
- Validates business rules:
  - If `alcance = PorMateria`, `materia_id` SHALL NOT be NULL.
  - If `alcance = PorCohorte`, `cohorte_id` SHALL NOT be NULL.
  - `inicio_en` SHALL be a valid datetime.
  - If `fin_en` is provided, `fin_en` SHALL be after `inicio_en`.
- Sets `publicado_por` to the current authenticated user.
- Persists via `AvisoRepository.create()`.
- Calls `audit()` with `AUDIT_AVISO_PUBLICAR` and appropriate detail.

#### Scenario: Publish global aviso succeeds

- **WHEN** a user with `avisos:publicar` publishes a Global aviso with valid data
- **THEN** the aviso SHALL be persisted with `alcance = 'Global'`
- **THEN** an audit entry SHALL be created with action `AVISO_PUBLICAR`

#### Scenario: Publish PorMateria without materia_id fails

- **WHEN** a user publishes an aviso with `alcance = 'PorMateria'` and `materia_id = NULL`
- **THEN** the service SHALL raise a `ValueError` with description "materia_id es requerido para alcance PorMateria"

#### Scenario: Publish PorCohorte without cohorte_id fails

- **WHEN** a user publishes an aviso with `alcance = 'PorCohorte'` and `cohorte_id = NULL`
- **THEN** the service SHALL raise a `ValueError` with description "cohorte_id es requerido para alcance PorCohorte"

#### Scenario: Publish with fin_en before inicio_en fails

- **WHEN** a user publishes an aviso with `fin_en` set before `inicio_en`
- **THEN** the service SHALL raise a `ValueError` with description "fin_en debe ser posterior a inicio_en"

### Requirement: AvisoService — update aviso

The system SHALL provide an `actualizar()` method that:

- Loads the existing aviso by UUID (within tenant scope).
- Returns `None` if not found (yields 404).
- Updates allowed fields: alcance, materia_id, cohorte_id, rol_destino, severidad, titulo, cuerpo, inicio_en, fin_en, orden, activo, requiere_ack.
- Re-applies the same business rules as `publicar()`.
- Calls `audit()` with `AUDIT_AVISO_PUBLICAR`.

#### Scenario: Update existing aviso succeeds

- **WHEN** updating an existing aviso with valid changes
- **THEN** the aviso SHALL have its fields updated
- **THEN** an audit entry SHALL be created

#### Scenario: Update non-existent aviso returns None

- **WHEN** updating an aviso UUID that does not exist
- **THEN** the method SHALL return `None`

### Requirement: AvisoService — delete aviso (soft-delete)

The system SHALL provide an `eliminar()` method that:

- Loads the aviso by UUID (within tenant scope).
- Sets `deleted_at` to current timestamp (soft delete).
- Calls `audit()` with `AUDIT_AVISO_PUBLICAR` and `detalle={"accion": "eliminar"}`.

#### Scenario: Soft delete aviso

- **WHEN** deleting an existing aviso
- **THEN** the aviso SHALL have `deleted_at` set
- **THEN** the aviso SHALL no longer appear in `list_visibles()` results

### Requirement: AvisoService — get aviso with acknowledgment status for user

The system SHALL provide a `obtener()` method that:

- Loads the aviso by UUID (within tenant scope).
- Returns `None` if not found.
- If the user is requesting their own view, includes the user's acknowledgment status (`confirmado` boolean, `confirmado_at` if confirmed).

#### Scenario: Get aviso returns acknowledgment status

- **WHEN** a user retrieves an aviso that they have confirmed
- **THEN** the result SHALL include `confirmado = true` and `confirmado_at` timestamp

#### Scenario: Get aviso returns unconfirmed status

- **WHEN** a user retrieves an aviso that requires ack but they have NOT confirmed
- **THEN** the result SHALL include `confirmado = false` and `confirmado_at = null`

### Requirement: AvisoService — confirmar lectura (acknowledgment)

The system SHALL provide a `confirmar_lectura()` method that:

- Loads the aviso by UUID (within tenant scope).
- Returns `None` if aviso not found (yields 404).
- If the aviso has `deleted_at` set, raises `ValueError` ("no se puede confirmar un aviso eliminado").
- If `requiere_ack = false`, raises `ValueError` ("el aviso no requiere confirmación").
- Calls `repository.confirmar_ack(aviso_id, usuario_id)` — idempotent.
- Calls `audit()` with `AUDIT_AVISO_CONFIRMAR`.

#### Scenario: Confirmar aviso with requiere_ack=true succeeds

- **WHEN** a user confirms an aviso that requires acknowledgment
- **THEN** an `AcknowledgmentAviso` record SHALL be created
- **THEN** an audit entry SHALL be created with action `AVISO_CONFIRMAR`

#### Scenario: Confirmar aviso without requiere_ack fails

- **WHEN** a user attempts to confirm an aviso with `requiere_ack = false`
- **THEN** the service SHALL raise a `ValueError`

#### Scenario: Confirmar soft-deleted aviso fails

- **WHEN** a user attempts to confirm a soft-deleted aviso
- **THEN** the service SHALL raise a `ValueError`

### Requirement: AvisoService — list avisos visibles

The system SHALL provide a `listar_visibles()` method that:

- Accepts the current user's `usuario_id`, roles, materia_ids, and cohorte_ids.
- Delegates to `repository.list_visibles()`.
- For each aviso returned, includes the user's acknowledgment status (whether they have confirmed).
- Returns the list ordered by severity, orden, and inicio_en.

#### Scenario: List returns visibles with ack status

- **WHEN** calling `listar_visibles()` for a user
- **THEN** each aviso SHALL include a `confirmado` boolean field
