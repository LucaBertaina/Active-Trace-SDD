## ADDED Requirements

### Requirement: Refresh token SHALL rotate on each use

The system SHALL support refresh token rotation: each time a refresh token is used, it SHALL be invalidated (marked as used) and a NEW access token + refresh token pair SHALL be issued.

#### Scenario: Successful token refresh

- **WHEN** POST to `/api/auth/refresh` with a valid, unused refresh token
- **THEN** response status is 200
- **AND** the old refresh token is marked as `used_at` in the database
- **AND** a new access_token + refresh_token pair is returned
- **AND** the new refresh token has a different `jti` than the old one

### Requirement: Refresh token reuse SHALL revoke all sessions

The system SHALL detect refresh token reuse: if a `jti` that already has `used_at` set is presented, the system SHALL revoke ALL refresh tokens for that user (set `used_at` on all tokens belonging to that user with `used_at IS NULL`).

#### Scenario: Reusing an already-used refresh token revokes all sessions

- **WHEN** POST to `/api/auth/refresh` with a refresh token whose `jti` already has `used_at` set
- **THEN** response status is 401
- **AND** ALL refresh tokens for that user are marked as used in the database
- **AND** the user is forced to re-login

#### Scenario: Expired refresh token returns 401

- **WHEN** POST to `/api/auth/refresh` with a refresh token whose `exp` claim is in the past
- **THEN** response status is 401
- **AND** body indicates "Token expired"

#### Scenario: Invalid JWT signature on refresh

- **WHEN** POST to `/api/auth/refresh` with a tampered refresh token
- **THEN** response status is 401
- **AND** body indicates "Invalid token"

### Requirement: Access token SHALL expire in 15 minutes

The system SHALL issue access tokens with `exp` set to `iat + 15 minutes` (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`).

#### Scenario: Expired access token returns 401

- **WHEN** making an authenticated request with an access token whose `exp` is in the past
- **THEN** response status is 401
- **AND** body indicates "Token expired"

### Requirement: Access token claims SHALL include sub, tenant_id, roles

The system SHALL issue access tokens with these claims:
- `sub`: user UUID (required)
- `tenant_id`: tenant UUID
- `roles`: JSON array of role strings
- `exp`: expiration timestamp
- `type`: "access"

#### Scenario: Access token contains required claims

- **WHEN** decoding a valid access token
- **THEN** it contains `sub`, `tenant_id`, `roles`, `exp`, and `type="access"`
- **AND** the `sub` matches the authenticated user's UUID
- **AND** the `tenant_id` matches the user's tenant

### Requirement: get_current_user dependency SHALL resolve identity from JWT

The system SHALL provide a FastAPI dependency `get_current_user` that:
1. Extracts the Bearer token from the Authorization header
2. Verifies the JWT signature and expiration
3. Extracts `sub`, `tenant_id`, `roles` from claims
4. Returns a `CurrentUser` object (Pydantic model) with these fields

#### Scenario: Valid access token resolves user identity

- **WHEN** a request includes `Authorization: Bearer <valid_access_token>`
- **THEN** `get_current_user` returns a CurrentUser with matching sub, tenant_id, roles

#### Scenario: Missing Authorization header returns 401

- **WHEN** a request has no Authorization header
- **THEN** `get_current_user` raises HTTPException 401

#### Scenario: Invalid Bearer token returns 401

- **WHEN** a request includes `Authorization: Bearer <invalid_token>`
- **THEN** `get_current_user` raises HTTPException 401
