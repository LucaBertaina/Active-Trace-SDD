## ADDED Requirements

### Requirement: GET /avisos — list visible avisos

The system SHALL provide an endpoint `GET /api/v1/avisos` that:

- Requires authentication (JWT).
- Does NOT require a specific permission — visible avisos are accessible to all authenticated users.
- Returns all avisos visible to the current user, computed from their roles, materias, and cohortes.
- Each aviso in the response SHALL include:
  - `id`, `alcance`, `severidad`, `titulo`, `cuerpo`, `inicio_en`, `fin_en`, `activo`
  - `confirmado` (boolean) — whether the current user has confirmed this aviso.
  - `confirmado_at` (nullable ISO datetime) — when the user confirmed, if applicable.
  - `requiere_ack` (boolean) — whether this aviso requires acknowledgment.
- Response SHALL be ordered by severity (Crítico first), then `orden` ASC, then `inicio_en` DESC.
- Returns 200 with a JSON array of avisos.

#### Scenario: Get avisos returns visible list for user

- **WHEN** an authenticated user calls `GET /avisos`
- **THEN** the response SHALL have status 200
- **THEN** the response body SHALL be a JSON array
- **THEN** each item SHALL include `id`, `alcance`, `severidad`, `titulo`, `cuerpo`, `confirmado`, `requiere_ack`

### Requirement: GET /avisos/{id} — get single aviso

The system SHALL provide an endpoint `GET /api/v1/avisos/{id}` that:

- Requires authentication (JWT).
- Returns the aviso with the given UUID, if visible to the current user.
- Includes the user's acknowledgment status (`confirmado`, `confirmado_at`).
- Returns 404 if the aviso does not exist or is not visible to the user.
- Returns 200 with the full aviso object.

#### Scenario: Get aviso by ID returns aviso

- **WHEN** an authenticated user calls `GET /avisos/{id}` for a visible aviso
- **THEN** the response SHALL have status 200
- **THEN** the response body SHALL include `id`, `titulo`, `cuerpo`, `confirmado`

#### Scenario: Get aviso by non-existent ID returns 404

- **WHEN** an authenticated user calls `GET /avisos/{id}` with a non-existent UUID
- **THEN** the response SHALL have status 404

### Requirement: POST /avisos — publish aviso

The system SHALL provide an endpoint `POST /api/v1/avisos` that:

- Requires authentication (JWT).
- Requires permission `avisos:publicar`.
- Accepts a JSON body with all aviso fields (validated via Pydantic schema with `extra='forbid'`):
  - `alcance` (required, string enum)
  - `severidad` (required, string enum)
  - `titulo` (required, string, max 300 chars)
  - `cuerpo` (required, string)
  - `inicio_en` (required, ISO datetime)
  - `fin_en` (optional, ISO datetime)
  - `orden` (optional, integer, default 0)
  - `activo` (optional, boolean, default true)
  - `requiere_ack` (optional, boolean, default false)
  - `materia_id` (optional, UUID)
  - `cohorte_id` (optional, UUID)
  - `rol_destino` (optional, string)
- Validates business rules via `AvisoService.publicar()`.
- Returns 201 with the created aviso object.
- Returns 422 for validation errors.

#### Scenario: POST aviso creates successfully

- **WHEN** a user with `avisos:publicar` sends a valid POST request
- **THEN** the response SHALL have status 201
- **THEN** the response body SHALL include the created aviso with `id`

#### Scenario: POST aviso without permission returns 403

- **WHEN** a user WITHOUT `avisos:publicar` sends a POST request
- **THEN** the response SHALL have status 403

#### Scenario: POST aviso with extra fields returns 422

- **WHEN** a user sends a POST request with an undeclared field
- **THEN** the response SHALL have status 422

### Requirement: PUT /avisos/{id} — update aviso

The system SHALL provide an endpoint `PUT /api/v1/avisos/{id}` that:

- Requires authentication (JWT).
- Requires permission `avisos:publicar`.
- Accepts a JSON body with the same fields as POST (all optional for partial update).
- Updates via `AvisoService.actualizar()`.
- Returns 200 with the updated aviso object.
- Returns 404 if aviso not found.

#### Scenario: PUT aviso updates successfully

- **WHEN** a user with `avisos:publicar` sends a valid PUT request
- **THEN** the response SHALL have status 200
- **THEN** the aviso SHALL have updated fields

### Requirement: DELETE /avisos/{id} — soft-delete aviso

The system SHALL provide an endpoint `DELETE /api/v1/avisos/{id}` that:

- Requires authentication (JWT).
- Requires permission `avisos:publicar`.
- Soft-deletes via `AvisoService.eliminar()`.
- Returns 204 with no content.
- Returns 404 if aviso not found.

#### Scenario: DELETE aviso soft-deletes

- **WHEN** a user with `avisos:publicar` sends a DELETE request
- **THEN** the response SHALL have status 204
- **THEN** the aviso SHALL have `deleted_at` set

### Requirement: POST /avisos/{id}/confirmar — confirm acknowledgment

The system SHALL provide an endpoint `POST /api/v1/avisos/{id}/confirmar` that:

- Requires authentication (JWT).
- Requires permission `avisos:confirmar`.
- Delegates to `AvisoService.confirmar_lectura()`.
- Is idempotent: calling multiple times returns 200 without error.
- Returns 200 with `{"mensaje": "Lectura confirmada"}` (or existing confirmation).
- Returns 400 if the aviso does not require acknowledgment or is deleted.
- Returns 404 if aviso not found.

#### Scenario: POST confirmar succeeds

- **WHEN** a user with `avisos:confirmar` confirms an aviso that requires ack
- **THEN** the response SHALL have status 200
- **THEN** the response body SHALL contain `mensaje`

#### Scenario: POST confirmar is idempotent

- **WHEN** a user confirms the same aviso twice
- **THEN** both requests SHALL return status 200

#### Scenario: POST confirmar without permission returns 403

- **WHEN** a user WITHOUT `avisos:confirmar` sends a confirm request
- **THEN** the response SHALL have status 403

### Requirement: Schema definitions

The system SHALL define the following Pydantic v2 schemas with `extra='forbid'`:

- `AvisoCreateSchema` — all fields for creating an aviso.
- `AvisoUpdateSchema` — all fields optional for partial update.
- `AvisoResponseSchema` — full aviso response with `confirmado` and `confirmado_at`.
- `AvisoListSchema` — summary fields for list response.
- `ConfirmacionResponseSchema` — `mensaje` string field.

#### Scenario: Schemas reject extra fields

- **WHEN** creating an `AvisoCreateSchema` with an undeclared field
- **THEN** the schema SHALL raise a `ValidationError`
