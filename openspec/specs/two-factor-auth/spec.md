## ADDED Requirements

### Requirement: POST /api/auth/2fa/enroll SHALL generate TOTP secret

The system SHALL provide an authenticated endpoint `POST /api/auth/2fa/enroll` that generates a new TOTP secret for the current user. The secret SHALL be encrypted and stored as `totp_secret`. The response SHALL include a provisioning URI (for QR code generation).

The endpoint SHALL fail with 409 if the user already has 2FA enabled.

#### Scenario: First-time enrollment returns provisioning URI

- **WHEN** POST to `/api/auth/2fa/enroll` as an authenticated user WITHOUT 2FA enabled
- **THEN** response status is 200
- **AND** body contains `secret` (base32 string), `provisioning_uri` (string with `otpauth://` scheme)
- **AND** the `totp_secret` field is stored encrypted in the database
- **AND** `totp_enabled` remains `false` (must verify first)

#### Scenario: Enroll when 2FA already enabled returns 409

- **WHEN** POST to `/api/auth/2fa/enroll` as a user who already has `totp_enabled = true`
- **THEN** response status is 409
- **AND** body indicates "2FA already enabled"

### Requirement: POST /api/auth/2fa/verify SHALL confirm enrollment

The system SHALL provide an authenticated endpoint `POST /api/auth/2fa/verify` that accepts:
- `totp_code: str` — 6-digit TOTP code from authenticator app

On success: sets `totp_enabled = true`. On failure: returns 400.

#### Scenario: Valid TOTP code enables 2FA

- **WHEN** POST to `/api/auth/2fa/verify` with a valid TOTP code matching the stored secret
- **THEN** response status is 200
- **AND** `totp_enabled` is set to `true` in the database

#### Scenario: Invalid TOTP code returns 400

- **WHEN** POST to `/api/auth/2fa/verify` with an invalid TOTP code
- **THEN** response status is 400
- **AND** body indicates "Invalid code"
- **AND** `totp_enabled` remains `false`

### Requirement: POST /api/auth/2fa/authenticate SHALL complete login with 2FA

The system SHALL provide a public endpoint `POST /api/auth/2fa/authenticate` that accepts:
- `temp_token: str` — obtained from login when user has 2FA enabled
- `totp_code: str` — 6-digit TOTP code

On success: emits JWT pair (access + refresh). The temp_token SHALL be consumed (single-use).

#### Scenario: Valid temp_token + TOTP code emits JWT pair

- **WHEN** POST to `/api/auth/2fa/authenticate` with valid temp_token and valid TOTP code
- **THEN** response status is 200
- **AND** body contains `access_token`, `refresh_token`, `token_type: "bearer"`
- **AND** the temp_token is consumed (cannot be reused)

#### Scenario: Invalid TOTP code returns 401

- **WHEN** POST to `/api/auth/2fa/authenticate` with valid temp_token but invalid TOTP code
- **THEN** response status is 401
- **AND** body indicates "Invalid 2FA code"

#### Scenario: Expired temp_token returns 401

- **WHEN** POST to `/api/auth/2fa/authenticate` with an expired temp_token
- **THEN** response status is 401
- **AND** body indicates "Temp token expired"

#### Scenario: Reused temp_token returns 401

- **WHEN** POST to `/api/auth/2fa/authenticate` with a previously consumed temp_token
- **THEN** response status is 401
- **AND** body indicates "Token already used"
