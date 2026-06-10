# impersonacion Specification

## Purpose
Impersonation functionality allowing authorized users to act on behalf of other users within the same tenant, with full audit trail.

## Requirements

### Requirement: POST /api/v1/impersonacion/iniciar SHALL start an impersonation session

The system SHALL provide an authenticated endpoint `POST /api/v1/impersonacion/iniciar` that accepts:
- `usuario_id: uuid.UUID` — the UUID of the user to impersonate

The endpoint SHALL:
1. Require the `impersonacion:usar` permission via `require_permission("impersonacion:usar")`.
2. Verify that the target user exists and belongs to the same tenant as the current user.
3. Verify that the target user is active (`estado == "ACTIVO"`).
4. Reject impersonation of the current user themselves (no self-impersonation).
5. Register an `IMPERSONACION_INICIAR` event in the audit log with:
   - `actor_id`: current user (who initiates impersonation).
   - `impersonado_id`: target user (who is impersonated).
   - `detalle`: `{"usuario_impersonado_id": "...", "email": "..."}`.
6. Return a success response with the impersonated user's info.

The impersonation state SHALL be stored in a `contextvars` (`_impersonated_user`) and SHALL affect subsequent requests until `finalizar` is called.

#### Scenario: Successful impersonation start

- **WHEN** an authenticated user with `impersonacion:usar` calls `POST /api/v1/impersonacion/iniciar` with a valid `usuario_id` of another active user in the same tenant
- **THEN** response status is 200
- **AND** an `IMPERSONACION_INICIAR` audit log entry is created with correct `actor_id` and `impersonado_id`
- **AND** subsequent authenticated requests have `impersonado_id` set in `CurrentUser`

#### Scenario: Impersonation requires permission

- **WHEN** a user WITHOUT `impersonacion:usar` calls `POST /api/v1/impersonacion/iniciar`
- **THEN** response status is 403

#### Scenario: Impersonation of non-existent user returns 404

- **WHEN** calling `POST /api/v1/impersonacion/iniciar` with a `usuario_id` that does not exist
- **THEN** response status is 404

#### Scenario: Impersonation of inactive user returns 400

- **WHEN** calling `POST /api/v1/impersonacion/iniciar` with a `usuario_id` of an inactive user
- **THEN** response status is 400
- **AND** error detail indicates the user is not active

#### Scenario: Self-impersonation is rejected

- **WHEN** calling `POST /api/v1/impersonacion/iniciar` with the current user's own `usuario_id`
- **THEN** response status is 400
- **AND** error detail indicates self-impersonation is not allowed

#### Scenario: Impersonation across tenants is rejected

- **WHEN** calling `POST /api/v1/impersonacion/iniciar` with a `usuario_id` belonging to a different tenant
- **THEN** response status is 404 (user not found in this tenant)

### Requirement: POST /api/v1/impersonacion/finalizar SHALL end an impersonation session

The system SHALL provide an authenticated endpoint `POST /api/v1/impersonacion/finalizar` that:
1. Requires the `impersonacion:usar` permission.
2. Verifies that an impersonation session is currently active.
3. Registers an `IMPERSONACION_FINALIZAR` event in the audit log.
4. Clears the impersonation state from the `contextvars`.
5. Returns a success response.

#### Scenario: Successful impersonation end

- **WHEN** an authenticated user with an active impersonation session calls `POST /api/v1/impersonacion/finalizar`
- **THEN** response status is 200
- **AND** an `IMPERSONACION_FINALIZAR` audit log entry is created
- **AND** subsequent requests no longer have `impersonado_id` set in `CurrentUser`

#### Scenario: Finalizar without active impersonation returns 400

- **WHEN** an authenticated user WITHOUT an active impersonation session calls `POST /api/v1/impersonacion/finalizar`
- **THEN** response status is 400
- **AND** error detail indicates no active impersonation session

### Requirement: GET /api/v1/impersonacion/activo SHALL return current impersonation state

The system SHALL provide an authenticated endpoint `GET /api/v1/impersonacion/activo` that:
1. Requires `impersonacion:usar` permission.
2. Returns the currently impersonated user's info (id, nombre, apellidos, email) if an impersonation session is active.
3. Returns `null` if no impersonation session is active.

#### Scenario: Active impersonation returns user info

- **WHEN** an authenticated user with an active impersonation calls `GET /api/v1/impersonacion/activo`
- **THEN** response status is 200
- **AND** body contains the impersonated user's `id`, `nombre`, `apellidos`, `email`

#### Scenario: No active impersonation returns null

- **WHEN** an authenticated user without active impersonation calls `GET /api/v1/impersonacion/activo`
- **THEN** response status is 200
- **AND** body is `null`
