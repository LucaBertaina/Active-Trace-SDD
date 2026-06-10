## ADDED Requirements

### Requirement: POST /api/auth/forgot SHALL generate single-use recovery token

The system SHALL provide a public endpoint `POST /api/auth/forgot` that accepts:
- `email: str` — the user's email

The endpoint SHALL:
1. Look up user by email (within any tenant — or we can require tenant context; for MVP, search across tenants or accept tenant_id in body)
2. If found: generate a recovery token (UUID v4), store in `recovery_token` table with `user_id`, `expires_at` (now + 15 min), `used_at = NULL`
3. For MVP: return success and log the recovery URL (actual email sending is a future concern)
4. If NOT found: still return success (don't reveal whether the email exists — user enumeration prevention)

#### Scenario: Forgot with existing email returns success

- **WHEN** POST to `/api/auth/forgot` with an email that exists in the system
- **THEN** response status is 200
- **AND** a recovery_token record is created with `expires_at = now + 15 min`, `used_at = NULL`
- **AND** the recovery URL is logged (for MVP)

#### Scenario: Forgot with non-existing email returns success (no enumeration)

- **WHEN** POST to `/api/auth/forgot` with an email that does NOT exist
- **THEN** response status is 200
- **AND** NO recovery_token record is created
- **AND** the response is identical to the success case (indistinguishable)

### Requirement: POST /api/auth/reset SHALL validate token and update password

The system SHALL provide a public endpoint `POST /api/auth/reset` that accepts:
- `token: str` — the recovery token
- `new_password: str` — new plaintext password

The endpoint SHALL:
1. Find the recovery_token by token value
2. Validate: not expired (`expires_at > now`), not used (`used_at IS NULL`)
3. Hash the new password with Argon2id
4. Update user's `password_hash`
5. Mark token as `used_at = now()`
6. Revoke all refresh tokens for that user (force re-login)

#### Scenario: Valid token resets password

- **WHEN** POST to `/api/auth/reset` with a valid, unused, non-expired recovery token and a new password
- **THEN** response status is 200
- **AND** the user's password_hash is updated to the new Argon2id hash
- **AND** the recovery token is marked as used
- **AND** all refresh tokens for that user are revoked

#### Scenario: Expired token returns 400

- **WHEN** POST to `/api/auth/reset` with an expired recovery token
- **THEN** response status is 400
- **AND** body indicates "Token expired"

#### Scenario: Already-used token returns 400

- **WHEN** POST to `/api/auth/reset` with a previously used recovery token
- **THEN** response status is 400
- **AND** body indicates "Token already used"

#### Scenario: Invalid token returns 400

- **WHEN** POST to `/api/auth/reset` with a non-existent recovery token
- **THEN** response status is 400
- **AND** body indicates "Invalid token"

### Requirement: Recovery token SHALL expire in 15 minutes

The system SHALL configure recovery token expiration via `RECOVERY_TOKEN_EXPIRE_MINUTES` setting (default: 15). Tokens beyond this window from `created_at` are considered expired.

#### Scenario: Expired token cannot be used after threshold

- **WHEN** POST to `/api/auth/reset` with a token created more than 15 minutes ago
- **THEN** the system rejects the request with "Token expired"
