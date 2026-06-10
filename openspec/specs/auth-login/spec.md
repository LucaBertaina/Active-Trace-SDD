## ADDED Requirements

### Requirement: POST /api/auth/login SHALL validate credentials and emit JWT pair

The system SHALL provide a public endpoint `POST /api/auth/login` that accepts:
- `email: str` — the user's email
- `password: str` — the user's plaintext password

The endpoint SHALL:
1. Compute `sha256(lower(email))` and look up user by `(tenant_id, email_hash)`
2. Verify password against stored Argon2id hash
3. Check `is_active` — inactive users SHALL receive 403
4. If `totp_enabled` is false: emit access token (15 min) + refresh token (7 days)
5. If `totp_enabled` is true: return `{requires_2fa: true, temp_token: "..."}` (short-lived JWT, 5 min)
6. The tenant_id SHALL be resolved from the user record, NOT from any request parameter

#### Scenario: Successful login without 2FA

- **WHEN** POST to `/api/auth/login` with valid email+password for a user WITHOUT 2FA enabled
- **THEN** response status is 200
- **AND** body contains `access_token` (string), `refresh_token` (string), `token_type: "bearer"`, `expires_in: 900`
- **AND** a new refresh_token record is created in the database

#### Scenario: Successful login with 2FA enabled

- **WHEN** POST to `/api/auth/login` with valid email+password for a user WITH 2FA enabled
- **THEN** response status is 200
- **AND** body contains `requires_2fa: true`, `temp_token` (string)
- **AND** NO access_token or refresh_token is emitted yet

#### Scenario: Invalid email returns 401

- **WHEN** POST to `/api/auth/login` with an email not registered in the tenant
- **THEN** response status is 401
- **AND** body contains error detail (generic: "Invalid credentials")
- **AND** the response does NOT reveal whether the email exists

#### Scenario: Invalid password returns 401

- **WHEN** POST to `/api/auth/login` with a valid email but wrong password
- **THEN** response status is 401
- **AND** body contains error detail (generic: "Invalid credentials")

#### Scenario: Inactive user returns 403

- **WHEN** POST to `/api/auth/login` with valid credentials for a user where `is_active = false`
- **THEN** response status is 403
- **AND** body indicates account is disabled

#### Scenario: Tenant is resolved from user record, not from request

- **WHEN** POST to `/api/auth/login` with valid credentials
- **THEN** the JWT `tenant_id` claim matches the user's tenant_id
- **AND** any tenant_id in the request body/headers is ignored

### Requirement: POST /api/auth/logout SHALL revoke refresh token

The system SHALL provide an authenticated endpoint `POST /api/auth/logout` that accepts the refresh token in the request body and marks it as used (sets `used_at`).

#### Scenario: Successful logout

- **WHEN** POST to `/api/auth/logout` with a valid refresh token in body
- **THEN** response status is 200
- **AND** the refresh_token record in DB has `used_at` set
- **AND** subsequent refresh attempts with that token fail

#### Scenario: Logout with invalid token

- **WHEN** POST to `/api/auth/logout` with an expired or already-used refresh token
- **THEN** response status is 200 (idempotent — no error revealed)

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

### Requirement: Rate limiting SHALL apply to login endpoint

See `rate-limiting` spec for detailed requirements on rate limiting behavior.
