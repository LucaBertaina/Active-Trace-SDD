## Context

activia-trace tiene implementada la infraestructura base (C-01: FastAPI skeleton, PostgreSQL, Docker, OpenTelemetry) y el modelo multi-tenant (C-02: Tenant model, repositories, tenancy context). **No existe aún autenticación.** El placeholder `get_current_user` en `dependencies.py` está sin implementar; no hay forma de identificar al usuario, proteger rutas ni auditar acciones.

Este change implementa el sistema de autenticación completo según ADR-001 (auth propio): JWT con access token corto + refresh rotation, 2FA TOTP opcional, password hashing con Argon2id, rate limiting y recuperación de contraseña.

**Stack actual relevante:**
- FastAPI async con SQLAlchemy 2.0 async
- `python-jose` ya presente para JWT
- `argon2-cffi` ya presente para password hashing
- `cryptography.fernet` para cifrado AES-256 de PII
- `slowapi` y `pyotp` deben agregarse
- Settings ya tiene `SECRET_KEY` (min 32 chars), `ENCRYPTION_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES=15`

## Goals / Non-Goals

**Goals:**
- Modelo `User` con email cifrado (único dentro del tenant), password Argon2id, roles como JSONB, soporte 2FA TOTP
- Login con validación de credenciales + rate limiting (5/60s por IP+email)
- JWT access token (15 min) + refresh token (7 días) con rotación y detección de reuse
- 2FA TOTP opcional por usuario con flujo enroll → verify → authenticate gate
- Recuperación de contraseña con single-use token (15 min exp)
- Dependency `get_current_user` que resuelve identity + tenant desde JWT
- Tests obligatorios: login OK/KO, refresh rotation (reuse invalidates all), 2FA flow, recovery single-use, rate limit, identity immutable from parameter

**Non-Goals:**
- Implementar envío real de emails (MVP devuelve success + loggea token URL, el envío se integra después con el worker de comunicaciones)
- Impersonación (C-05 audit-log o change posterior)
- RBAC fino con `require_permission` (C-04)
- SSO con Moodle (Fase 2 — ADR-001)
- Rate limiting en otros endpoints (solo login por ahora)
- Refresh token persistence in Redis/memcached (DB PostgreSQL es suficiente para MVP)

## Decisions

### D1 — Email lookup: deterministic hash alongside encrypted value

**Problema:** El email se almacena cifrado con Fernet (AES-256) porque es PII. Pero necesitamos:
- Hacer login por email (lookup exacto)
- Unique constraint `(tenant_id, email)` — no podemos hacer unique sobre un valor cifrado (cada Fernet encrypt produce output distinto)

**Decisión:** Almacenar dos columnas:
- `email`: cifrado con Fernet (AES-256) — la PII real
- `email_hash`: SHA-256 deterministic hash del email en minúsculas, en texto plano

**Restricciones:**
- `UNIQUE(tenant_id, email_hash)` garantiza unicidad dentro del tenant
- El lookup de login usa `WHERE tenant_id = ? AND email_hash = sha256(lower(email))`
- `email_hash` NO se considera PII (es hash one-way de un dato que el usuario ya conoce — su propio email). El hash no permite reconstruir el original.
- `email_hash` nunca se expone en responses ni logs

**Alternativas consideradas:**
- **Deterministic encryption (AES-SIV):** más seguro pero requiere otra clave, más complejo, y la ganancia marginal (un hash es suficiente para lookup).
- **Blind index:** patrón más elaborado (HMAC + key derivation), sobreingeniería para este caso. Podemos migrar a blind index después si la auditoría lo exige.

### D2 — Password hashing: Argon2id con parámetros por defecto

**Decisión:** Usar `argon2.PasswordHasher` de `argon2-cffi` con sus parámetros por defecto (t=2, m=19456K, p=1). El password_hash NO se cifra (Argon2id ya es un hash diseñado para almacenamiento de credenciales). Este módulo no loggea ni expone hashes.

**Alternativa considerada:** bcrypt — desestimada porque Argon2id es el ganador del PHC y está recomendado por OWASP.

### D3 — JWT access token claims mínimos

**Decisión:**
- **Access token** (15 min): `sub` (user_id UUID), `tenant_id`, `roles` (JSONB array), `exp`, `type="access"`
- **Refresh token** (7 días): `sub` (user_id), `jti` (UUID único para tracking), `exp`, `type="refresh"`
- **Temp token** (5 min, para 2FA gate): `sub` (user_id), `exp`, `type="temp"`

**Por qué NO incluir permisos en el JWT:** los permisos se resuelven server-side desde la matriz RBAC (C-04). Incluirlos en el token los volvería difíciles de revocar y aumenta el tamaño del JWT innecesariamente. Los roles en el token son un shortcut para UI (menú adaptativo), no para autorización server-side.

**Alternativa considerada:** incluir permisos en el token para evitar lookup en cada request — desestimada por el principio de fail-closed y revocabilidad inmediata.

### D4 — Refresh rotation con reuse detection

**Decisión:** Tabla `refresh_token` con columnas `jti`, `user_id`, `expires_at`, `used_at` (nullable).
- En `/refresh`: se marca el refresh token actual como `used_at = now()`, se emite un nuevo par.
- Si se presenta un `jti` que ya tiene `used_at` no nulo → se revocan **todos** los refresh tokens de ese usuario (fuerza re-login completo).
- Esto mitiga el ataque de robo de refresh token: si un atacante roba un token y la víctima lo usa legítimamente, el reuse del atacante revoca ambas sesiones.

**Alternativa considerada:** refresh token cifrado (JWE) sin persistencia — más simple en DB pero sin capacidad de revocación forzada. La tabla permite revocación administrativa individual.

### D5 — 2FA flow: temp_token gate

**Decisión:** El flujo de login con 2FA usa un temp_token intermedio:
1. `POST /login` con credenciales correctas → si `totp_enabled` → response `{requires_2fa: true, temp_token: "..."}`
2. Cliente envía `temp_token` + `totp_code` a `POST /auth/2fa/authenticate`
3. Server verifica temp_token (5 min), valida TOTP, emite JWT pair

**Por qué no incluir el TOTP en el mismo request de login:** el 2FA es un factor aparte; el cliente debe mostrar un input separado para el código. Separar los endpoints permite que el frontend maneje el flujo como una pantalla aparte (mejor UX) y que la API no mezcle concerns.

**Alternativa considerada:** campo `totp_code` opcional en el body de login — desestimada porque mezcla dos factores en un solo endpoint, empeora la experiencia de error handling y complica la diferenciación entre "password incorrecta" vs "TOTP incorrecto" en logs de auditoría.

### D6 — Rate limiting: slowapi middleware

**Decisión:** Usar `slowapi` (FastAPI middleware) con `Limiter` y store en memoria.
- Límite: `5/minute` por clave compuesta `ip + email` en el endpoint de login.
- Slowapi es la solución recomendada por FastAPI docs, es mantenida, y su store en memoria es suficiente para MVP.
- Para producción multi-tenant se puede migrar a Redis store sin cambiar la interfaz.

**Alternativa considerada:** custom in-memory counter con diccionario + timestamps — más control pero reinventar la rueda. Slowapi ya maneja sliding window, headers de rate limit, y tiene soporte asíncrono.

## Risks / Trade-offs

- **[R1] Token revocation scope**: la tabla `refresh_token` en DB agrega latencia a cada refresh (un INSERT + un SELECT). Para el volumen esperado (cientos de usuarios, refrescos cada 7 días) es despreciable. Si escala, migrar a Redis como store de refresh tokens.
  → **Mitigación**: benchmark durante desarrollo; si >5ms por refresh, considerar Redis.

- **[R2] Single point of failure**: SECRET_KEY comprometido permite forjar tokens arbitrarios.
  → **Mitigación**: rotación de clave documentada en runbook; no hardcodear, siempre desde env var; validado en C-01 (min 32 chars).

- **[R3] Fernet key rotation invalidates encrypted emails**: si se rota ENCRYPTION_KEY, los emails existentes no pueden descifrarse con la nueva clave.
  → **Mitigación**: implementar re-encrypt migration script que descifra con clave vieja y recifra con clave nueva. No es parte de este change pero debe documentarse.

- **[R4] Hash collision en email_hash**: SHA-256 tiene probabilidad negligible de colisión. No es un riesgo práctico.
  → **Mitigación**: si ocurriera (imposible en la práctica), el UNIQUE constraint rechazaría el duplicado.

## Migration Plan

1. Agregar dependencias `pyotp` y `slowapi` a `pyproject.toml`
2. Generar migración Alembic 002 con tablas `user`, `refresh_token`, `recovery_token`
3. Implementar en orden (para que tests puedan escribirse incrementalmente):
   - `core/security.py`: funciones JWT + Argon2id + email hash
   - `repositories/user_repository.py`: create, find_by_email, find_by_id
   - `models/user.py`, `models/refresh_token.py`, `models/recovery_token.py`
   - `services/auth_service.py`: login core, verify password, emit tokens
   - `services/recovery_service.py`: forgot + reset
   - `services/two_factor_service.py`: enroll, verify, authenticate
   - Schemas Pydantic para cada request/response
   - Router `api/v1/routers/auth.py`
   - Rate limiter middleware en login
   - `core/dependencies.py`: implementar `get_current_user`
4. Tests TDD para cada capability

**Rollback:** Si el change falla, revertir la migración 002 (`alembic downgrade -1`), remover dependencias, restaurar `dependencies.py` a su placeholder.

## Open Questions

- **Ninguna**. Las decisiones están cerradas por ADR-001 (auth propio), ADR-002 (multi-tenancy row-level), y las reglas duras de seguridad en ARQUITECTURA.md §5. Las preguntas abiertas de la KB (PA-01, PA-07, PA-22, PA-23, PA-25) no afectan este change.
