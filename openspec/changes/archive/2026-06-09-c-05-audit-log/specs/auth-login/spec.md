## MODIFIED Requirements

### Requirement: CurrentUser schema SHALL include impersonado_id

The `CurrentUser` Pydantic model SHALL include a new optional field:
- `impersonado_id: uuid.UUID | None = None` — populated when the current request is under an impersonation session.

The `get_current_user` dependency SHALL detect active impersonation via `contextvars` and set `impersonado_id` accordingly.

#### Scenario: Normal request has impersonado_id as None

- **WHEN** an authenticated user makes a request without active impersonation
- **THEN** `CurrentUser.impersonado_id` is `None`

#### Scenario: Impersonated request has impersonado_id set

- **WHEN** an authenticated user makes a request after calling `POST /impersonacion/iniciar`
- **THEN** `CurrentUser.impersonado_id` is set to the UUID of the impersonated user
- **AND** `CurrentUser.id` remains the actor's UUID (who is impersonating)

#### Scenario: After ending impersonation, impersonado_id returns to None

- **WHEN** an authenticated user calls `POST /impersonacion/finalizar` and then makes a new request
- **THEN** `CurrentUser.impersonado_id` is `None` again
