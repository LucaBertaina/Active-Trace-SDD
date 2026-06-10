## 1. Dependencies & Config

- [x] 1.1 Add `pyotp` and `slowapi` to `pyproject.toml` dependencies
- [x] 1.2 Add `REFRESH_TOKEN_EXPIRE_DAYS` (default 7), `TOTP_ISSUER_NAME` (default "activia-trace"), `RECOVERY_TOKEN_EXPIRE_MINUTES` (default 15) to `Settings` in `core/config.py`
- [x] 1.3 Add `TEMP_TOKEN_EXPIRE_MINUTES` (default 5) to `Settings`

## 2. Core Security — JWT & Hashing

- [x] 2.1 **RED**: Write failing tests for `create_access_token` — validates claims (sub, tenant_id, roles, exp, type="access"), signature verification, expiration
- [x] 2.2 **GREEN**: Implement `create_access_token(data: dict, expires_delta: timedelta | None = None) -> str` in `core/security.py` using `python-jose` (jwt.encode with HS256)
- [x] 2.3 **TRIANGULATE**: Test that access token with modified signature raises `JWTError`
- [x] 2.4 **RED**: Write failing tests for `create_refresh_token` — includes jti, type="refresh", sub
- [x] 2.5 **GREEN**: Implement `create_refresh_token(user_id: str) -> str` with `uuid.uuid4()` as jti
- [x] 2.6 **RED**: Write failing tests for `verify_token` — returns decoded payload for valid token, raises for expired/invalid
- [x] 2.7 **GREEN**: Implement `verify_token(token: str, expected_type: str | None = None) -> dict` — decodes, validates signature, checks type claim
- [x] 2.8 **RED**: Write failing tests for `hash_password` / `verify_password`
- [x] 2.9 **GREEN**: Implement `hash_password(plain: str) -> str` and `verify_password(plain: str, hashed: str) -> bool` using `argon2.PasswordHasher`
- [x] 2.10 **RED**: Write failing tests for `hash_email` — deterministic, lowercase, SHA-256
- [x] 2.11 **GREEN**: Implement `hash_email(email: str) -> str` helper function
- [x] 2.12 **RED**: Write failing test that `require_current_user` raises 401 without Bearer header
- [x] 2.13 **GREEN**: Implement `require_current_user` dependency in `core/security.py` (placeholder interface)

## 3. Models — SQLAlchemy ORM

- [x] 3.1 **RED**: Write failing tests for User model fields and constraints
- [x] 3.2 **GREEN**: Create `models/user.py` — `User(Base, TimeStampedMixin, TenantScopedMixin)` with id, tenant_id, email, email_hash, password_hash, nombre, apellidos, roles (JSONB), is_active, totp_secret (nullable), totp_enabled. Added UNIQUE(tenant_id, email_hash) constraint.
- [x] 3.3 **RED**: Write failing tests for RefreshToken model
- [x] 3.4 **GREEN**: Create `models/refresh_token.py` — `RefreshToken(Base)` with id, jti (unique, index), user_id (FK), expires_at, used_at (nullable), created_at
- [x] 3.5 **RED**: Write failing tests for RecoveryToken model
- [x] 3.6 **GREEN**: Create `models/recovery_token.py` — `RecoveryToken(Base)` with id, token (unique, index), user_id (FK), expires_at, used_at (nullable), created_at
- [x] 3.7 Add all models to `models/__init__.py` exports

## 4. Migration 002

- [x] 4.1 Generate Alembic migration `002_create_user_refresh_recovery_tables` with `user`, `refresh_token`, `recovery_token` tables, including composite unique constraint on (tenant_id, email_hash), FK references, and indexes on jti, token, user_id columns
- [x] 4.2 **RED**: Write failing test that migration 002 runs cleanly (up + down)
- [x] 4.3 Run migration up and verify schema against model definitions

## 5. Repositories

- [x] 5.1 **RED**: Write failing tests for UserRepository — create, find_by_email (using email_hash lookup), find_by_id, soft_delete
- [x] 5.2 **GREEN**: Create `repositories/user_repository.py` — `UserRepository(BaseRepository[User])` with `find_by_email(tenant_id, email)`, `find_by_id(user_id)`. Email lookup uses hash_email. Tenant-scoped inherited from BaseRepository.
- [x] 5.3 **RED**: Write failing tests for RefreshTokenRepository — create, find_by_jti, mark_used, revoke_all_for_user
- [x] 5.4 **GREEN**: Create `repositories/refresh_token_repository.py` with `create(jti, user_id, expires_at)`, `find_by_jti(jti)`, `mark_used(jti)`, `revoke_all_for_user(user_id)`
- [x] 5.5 **RED**: Write failing tests for RecoveryTokenRepository — create, find_by_token, mark_used
- [x] 5.6 **GREEN**: Create `repositories/recovery_token_repository.py` with `create(user_id, token, expires_at)`, `find_by_token(token)`, `mark_used(token)`
- [x] 5.7 Add all repositories to `repositories/__init__.py` exports

## 6. Auth Service — Login & Token Emission

- [x] 6.1 **RED**: Write failing tests for `authenticate_user` — valid credentials returns user, invalid email returns None, invalid password returns None, inactive user raises, tenant_id from user record
- [x] 6.2 **GREEN**: Implement `authenticate_user(db, tenant_id, email, password) -> User | None` in `services/auth_service.py` — find user by email_hash, verify password, check is_active
- [x] 6.3 **RED**: Write failing tests for `login` — returns token pair for non-2FA user, returns temp_token for 2FA user
- [x] 6.4 **GREEN**: Implement `login(db, tenant_id, email, password) -> LoginResult` — calls authenticate_user, if 2FA disabled creates refresh_token record and returns JWT pair, if 2FA enabled creates temp_token
- [x] 6.5 **RED**: Write failing tests for `logout` — marks refresh token as used
- [x] 6.6 **GREEN**: Implement `logout(db, refresh_token_str)` — decodes token, extracts jti, marks as used

## 7. JWT Refresh Rotation Service

- [x] 7.1 **RED**: Write failing tests for `refresh` — valid token rotates (old marked used, new pair issued), reused token revokes all sessions, expired token raises
- [x] 7.2 **GREEN**: Implement `refresh(db, refresh_token_str) -> TokenPair` in `services/auth_service.py` — verify token, check used_at, if already used → revoke_all_for_user and raise, otherwise mark_used + issue new pair
- [x] 7.3 **TRIANGULATE**: Test that after reuse detection, ALL old tokens for that user are revoked (cannot use any previous refresh token)

## 8. 2FA TOTP Service

- [x] 8.1 **RED**: Write failing tests for `enroll_2fa` — generates secret, returns provisioning URI, fails if already enabled
- [x] 8.2 **GREEN**: Implement `enroll_2fa(user) -> EnrollResult` in `services/two_factor_service.py` — uses `pyotp.totp.TOTP()`, generates secret, encrypts and stores totp_secret, returns secret + provisioning_uri
- [x] 8.3 **RED**: Write failing tests for `verify_2fa_enroll` — valid code enables 2FA, invalid code returns error
- [x] 8.4 **GREEN**: Implement `verify_2fa_enroll(db, user, totp_code) -> bool` — validates code against stored secret, sets totp_enabled = true
- [x] 8.5 **RED**: Write failing tests for `authenticate_2fa` — valid temp_token + totp_code emits JWT pair, consumed temp_token fails
- [x] 8.6 **GREEN**: Implement `authenticate_2fa(db, temp_token, totp_code) -> TokenPair` — verifies temp_token, validates TOTP, creates refresh_token, returns JWT pair

## 9. Password Recovery Service

- [x] 9.1 **RED**: Write failing tests for `forgot_password` — generates and stores recovery token, same response for existing and non-existing emails
- [x] 9.2 **GREEN**: Implement `forgot_password(db, email) -> None` in `services/recovery_service.py` — looks up user, if found generates UUID token, stores in recovery_token table, logs recovery URL
- [x] 9.3 **RED**: Write failing tests for `reset_password` — valid token updates password and marks used, invalid/expired/used returns error
- [x] 9.4 **GREEN**: Implement `reset_password(db, token, new_password) -> None` — validates token, hashes new password, updates user, marks token used, revokes all refresh tokens

## 10. Schemas — Pydantic DTOs

- [x] 10.1 Create `schemas/auth.py` with request/response models:
  - `LoginRequest(email: str, password: str)` — `extra='forbid'`
  - `LoginResponse(access_token: str, refresh_token: str, token_type: str, expires_in: int)` — `extra='forbid'`
  - `LoginResponse2FA(requires_2fa: bool, temp_token: str)` — `extra='forbid'`
  - `RefreshRequest(refresh_token: str)` — `extra='forbid'`
  - `RefreshResponse(access_token: str, refresh_token: str, token_type: str)` — `extra='forbid'`
  - `LogoutRequest(refresh_token: str)` — `extra='forbid'`
  - `Enroll2FAResponse(secret: str, provisioning_uri: str)` — `extra='forbid'`
  - `Verify2FARequest(totp_code: str)` — `extra='forbid'`
  - `Authenticate2FARequest(temp_token: str, totp_code: str)` — `extra='forbid'`
  - `ForgotRequest(email: str)` — `extra='forbid'`
  - `ResetRequest(token: str, new_password: str)` — `extra='forbid'`
  - `CurrentUser(id: UUID, tenant_id: UUID, roles: list[str], email: str, nombre: str, apellidos: str)`

## 11. Auth Router — All Endpoints

- [x] 11.1 **RED**: Write failing integration tests (using TestClient) for `POST /api/auth/login` — happy path, invalid creds, 2FA flow start, rate limit
- [x] 11.2 **GREEN**: Create `api/v1/routers/auth.py` — `POST /login` endpoint calling auth_service.login, with tenant context from header/middleware
- [x] 11.3 **GREEN**: Implement `POST /auth/refresh` endpoint
- [x] 11.4 **GREEN**: Implement `POST /auth/logout` endpoint
- [x] 11.5 **GREEN**: Implement `POST /auth/2fa/enroll` endpoint (requires current_user)
- [x] 11.6 **GREEN**: Implement `POST /auth/2fa/verify` endpoint (requires current_user)
- [x] 11.7 **GREEN**: Implement `POST /auth/2fa/authenticate` endpoint (public, with temp_token)
- [x] 11.8 **GREEN**: Implement `POST /auth/forgot` endpoint (public)
- [x] 11.9 **GREEN**: Implement `POST /auth/reset` endpoint (public)
- [x] 11.10 **TRIANGULATE**: Test that tenant_id from user record is used, not from request body

## 12. get_current_user Dependency

- [x] 12.1 Implement `get_current_user` in `core/dependencies.py` — extracts Bearer token from Authorization header, calls verify_token (expects type="access"), returns `CurrentUser` schema
- [x] 12.2 Replace placeholder `get_tenant_context` docstring to reference JWT resolution (implementation stays as-is for C-02 compatibility, but behavior changes to extract from JWT)
- [x] 12.3 **RED**: Write failing tests that `get_current_user` rejects requests without Authorization header, with expired token, with invalid signature, with refresh token (wrong type)
- [x] 12.4 **TRIANGULATE**: Test that protected endpoint using `get_current_user` returns CurrentUser matching the token claims

## 13. Rate Limiting Middleware

- [x] 13.1 **RED**: Write failing tests for rate limit on login — 5 failed attempts in 60s returns 429 on 6th, rate limit resets after window, successful login resets counter
- [x] 13.2 **GREEN**: Configure slowapi `Limiter` in `main.py` with `5/minute` keyed by `ip` on login endpoint only
- [x] 13.3 **GREEN**: Apply `@limiter.limit` decorator to login endpoint
- [x] 13.4 **TRIANGULATE**: Test rate limit headers present in response

## 14. Encryption — Email helpers in security module

- [x] 14.1 Add `encrypt_email(plain: str) -> str` and `decrypt_email(cipher: str) -> str` wrappers in `core/security.py` (reuse existing Fernet encrypt/decrypt)
- [x] 14.2 **TRIANGULATE**: Test that encrypt_email produces different ciphertext for same plaintext (Fernet is non-deterministic)

## 15. Integration Tests — End-to-End Auth Flows

- [x] 15.1 Write E2E test: register user (via factory), login, use access token for authenticated request, refresh, use new access token, logout, verify refresh token is invalidated
- [x] 15.2 Write E2E test: login with 2FA user, get temp_token, submit TOTP code, get JWT pair, verify access works
- [x] 15.3 Write E2E test: forgot password, get recovery token (from logs), reset password, login with new password, verify old password fails
- [x] 15.4 Write E2E test: refresh token reuse detected → all sessions revoked, forced re-login
- [x] 15.5 Write E2E test: identity immutable from request parameter (tenant_id in body is ignored)
- [x] 15.6 Verify all tests pass with ≥80% line coverage and ≥90% business rule coverage
