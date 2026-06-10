## Why

activia-trace es una plataforma multi-tenant que consolida datos académicos sensibles y gestiona comunicación saliente. Sin un sistema de autenticación robusto, no puede operar en producción: no hay forma de identificar quién accede, proteger datos entre tenants, ni auditar acciones. Este change implementa el sistema de autenticación completo (JWT con refresh rotation, 2FA opcional, rate limiting, recuperación de contraseña) que es la puerta de entrada a toda la plataforma.

## What Changes

- **User model** (nueva migración 002) — entidad `user` con email cifrado (único dentro del tenant), password hasheado con Argon2id, roles como JSONB, soporte para 2FA TOTP.
- **`POST /api/auth/login`** — valida email + password, emite JWT access token (15 min) + refresh token (7 días con rotación).
- **`POST /api/auth/refresh`** — rota el refresh token: invalida el anterior, emite par nuevo.
- **`POST /api/auth/logout`** — revoca la sesión activa.
- **`POST /api/auth/2fa/enroll`** — genera secreto TOTP y provisioning URI para la app de autenticación.
- **`POST /api/auth/2fa/verify`** — valida código TOTP y habilita 2FA.
- **`POST /api/auth/2fa/authenticate`** — segundo factor tras password OK (intercambia temp_token + código TOTP por JWT pair).
- **`POST /api/auth/forgot`** — genera recovery token single-use (15 min exp) almacenado en DB.
- **`POST /api/auth/reset`** — valida recovery token, actualiza password, invalida token.
- **Rate limiting** — 5 intentos/60s por IP+email en login (slowapi middleware).
- **Dependency `get_current_user`** — resuelve identity + tenant desde JWT verificado, reemplaza el placeholder actual.
- **Migration 002** — tablas `user`, `refresh_token`, `recovery_token`.

## Capabilities

### New Capabilities
- `user-model`: Entidad User (email cifrado, password Argon2id, roles JSONB, 2FA TOTP, composite unique tenant_id+email_hash).
- `auth-login`: Endpoint login con rate limiting, validación de credenciales, emisión de JWT pair.
- `jwt-refresh-rotation`: Refresh token con rotación (jti tracking, reuse detection → revoke all sessions).
- `two-factor-auth`: 2FA TOTP opcional por usuario (enroll, verify, authenticate gate).
- `password-recovery`: Forgot + reset con single-use token de corta expiración.
- `rate-limiting`: Rate limit de 5 intentos/60s por IP+email en login.

### Modified Capabilities
<!-- No existing capabilities are modified. This is the first auth change. -->

## Impact

- **New dependencies**: `pyotp`, `slowapi` (rate limiting). Already present: `python-jose` (JWT), `argon2-cffi` (password hashing).
- **New models**: `User`, `RefreshToken`, `RecoveryToken` — migration 002.
- **New schemas (Pydantic)**: login request/response, refresh request, 2FA request, forgot/reset request.
- **New services**: `auth_service.py`, `two_factor_service.py`, `recovery_service.py`.
- **New repositories**: `user_repository.py`, `refresh_token_repository.py`, `recovery_token_repository.py`.
- **New routers**: `auth.py` under `api/v1/routers/`.
- **Modified `core/security.py`**: add `create_access_token`, `create_refresh_token`, `verify_token`, `hash_password`, `verify_password`.
- **Modified `core/dependencies.py`**: implement `get_current_user`.
- **Modified `core/config.py`**: add `REFRESH_TOKEN_EXPIRE_DAYS`, `TOTP_ISSUER_NAME`, `RECOVERY_TOKEN_EXPIRE_MINUTES`.
- **Governance**: CRITICAL — auth es el cimiento de seguridad del sistema. Cada decisión de diseño debe ser explícita con alternativas consideradas y tradeoffs documentados.
