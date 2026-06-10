## ADDED Requirements

### Requirement: User model SHALL store identity and authentication data

The system SHALL maintain a `user` table that stores user identity, authentication credentials, and 2FA configuration. Each user belongs to exactly one tenant. The model SHALL extend from `Base` + `TimeStampedMixin` + `TenantScopedMixin`.

**Fields:**
| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | UUID | PK, auto-generated | Internal identity, NOT legajo |
| tenant_id | UUID | FK → tenant.id, NOT NULL | Tenant scope (via TenantScopedMixin) |
| email | String | Encrypted (Fernet AES-256) | PII — never logged in plaintext |
| email_hash | String | NOT NULL, UNIQUE(tenant_id, email_hash) | SHA-256 deterministic hash for lookup |
| password_hash | String(255) | NOT NULL | Argon2id hash — NOT encrypted |
| nombre | String(100) | NOT NULL | |
| apellidos | String(100) | NOT NULL | |
| roles | JSONB | NOT NULL, default `[]` | Array of role strings, e.g. `["profesor"]`. **DEPRECATED** — use Asignacion for new authorization logic |
| is_active | Boolean | NOT NULL, default `true` | Soft-disable account without delete. Kept in sync with `estado`: ACTIVO→true, INACTIVO→false |
| totp_secret | String | NULLABLE, encrypted (Fernet) | TOTP seed — PII, never logged |
| totp_enabled | Boolean | NOT NULL, default `false` | Whether 2FA is enforced on login |
| dni | String(255) | NULLABLE, encrypted (Fernet AES-256) | PII — never logged in plaintext |
| cuil | String(255) | NULLABLE, encrypted (Fernet AES-256) | PII — never logged in plaintext |
| cbu | String(255) | NULLABLE, encrypted (Fernet AES-256) | PII — never logged in plaintext |
| alias_cbu | String(255) | NULLABLE, encrypted (Fernet AES-256) | PII — never logged in plaintext |
| banco | String(100) | NULLABLE | Plain text |
| regional | String(100) | NULLABLE | Plain text |
| legajo | String(50) | NULLABLE | Business attribute, NOT an identifier |
| legajo_profesional | String(50) | NULLABLE | Professional license number |
| facturador | Boolean | NOT NULL, default `false` | Whether user handles billing |
| estado | Enum(EstadoUsuario) | NOT NULL, default `ACTIVO` | Business status: ACTIVO / INACTIVO |

#### Scenario: Create a new user within a tenant

- **WHEN** a new user is created with valid tenant_id, email, password_hash, nombre, apellidos
- **THEN** the system stores the user record with id, created_at, updated_at, and default roles = `[]`, is_active = true, totp_enabled = false

#### Scenario: Email uniqueness within tenant

- **WHEN** creating a user with email that already exists in the same tenant
- **THEN** the system raises an integrity error (unique constraint on tenant_id + email_hash)

#### Scenario: Same email in different tenants

- **WHEN** creating a user with email that exists in a DIFFERENT tenant
- **THEN** the system creates the user successfully (uniqueness is scoped per tenant)

#### Scenario: Email is encrypted at rest

- **WHEN** querying the user table directly (not via repository)
- **THEN** the email column contains ciphertext, not the plain email address

#### Scenario: Password hash is NOT encrypted

- **WHEN** inspecting the password_hash column directly
- **THEN** the value is an Argon2id hash string (starts with `$argon2id$`), not plaintext and not Fernet-encrypted

#### Scenario: TOTP secret is encrypted when stored

- **WHEN** a user has totp_secret set
- **THEN** the database stores it as Fernet ciphertext, not plaintext

### Requirement: User repository SHALL provide tenant-scoped CRUD operations

The system SHALL provide a `UserRepository` extending `BaseRepository[User]` with at least:
- `create(data) -> User`
- `find_by_email(tenant_id, email) -> User | None`
- `find_by_id(user_id) -> User | None`
- `update(user_id, data) -> User`
- `soft_delete(user_id) -> None`

All queries SHALL be scoped by tenant_id by default (inherited from BaseRepository).

#### Scenario: Find user by email within tenant

- **WHEN** calling `find_by_email(tenant_id, email)` with an existing email
- **THEN** the system computes `sha256(lower(email))` and queries `WHERE tenant_id = ? AND email_hash = ?`
- **AND** returns the User with decrypted email

#### Scenario: Find user by email returns None for wrong tenant

- **WHEN** calling `find_by_email(tenant_id_A, email)` where email exists only in tenant_B
- **THEN** the system returns None

#### Scenario: Soft delete sets deleted_at

- **WHEN** calling `soft_delete(user_id)` on an active user
- **THEN** the system sets `deleted_at` to current timestamp
- **AND** subsequent `find_by_id` queries (with default soft-delete filter) exclude this user

### Requirement: Email hash SHALL be deterministic SHA-256

The system SHALL expose a helper function `hash_email(email: str) -> str` that:
- Strips whitespace
- Converts to lowercase
- Computes SHA-256 hex digest
- Is used by UserRepository for lookups and by model layer for unique constraint

#### Scenario: Email hash is deterministic

- **WHEN** calling `hash_email("User@Example.com")`
- **THEN** the result equals `hash_email("user@example.com")`

#### Scenario: Email hash is never exposed

- **WHEN** serializing a User to any API response
- **THEN** the `email_hash` field is excluded

### Requirement: User model stores encrypted PII fields

The system SHALL store the following PII fields encrypted at rest using AES-256 Fernet (`encrypt_value`/`decrypt_value`): `dni`, `cuil`, `cbu`, `alias_cbu`. Each SHALL be stored as `String(255)` nullable at DB level (encrypted value length varies). The system SHALL also add plain-text columns: `banco` (String(100), nullable), `regional` (String(100), nullable), `legajo` (String(50), nullable), `legajo_profesional` (String(50), nullable), `facturador` (Boolean, default false). An `estado` column SHALL be added as enum `EstadoUsuario` with values `ACTIVO` / `INACTIVO`, defaulting to `ACTIVO`. PII encryption/decryption SHALL be handled in the service layer (not in the model).

#### Scenario: Create user with PII

- **WHEN** an ADMIN sends POST `/api/v1/admin/usuarios` with `nombre`, `apellidos`, `email`, `password`, `dni`, `cuil`, `cbu`, `alias_cbu`, `banco`, `legajo`, `facturador`
- **THEN** the system creates a User record with PII fields encrypted at rest, returns a 201 response with the decrypted PII visible to the authorized ADMIN

#### Scenario: Update user PII

- **WHEN** an ADMIN sends PATCH `/api/v1/admin/usuarios/{id}` with updated `dni`, `cbu`
- **THEN** the system re-encrypts and stores the updated values, returns the full updated user with decrypted PII

#### Scenario: Soft-delete user (desactivar)

- **WHEN** an ADMIN sends DELETE `/api/v1/admin/usuarios/{id}`
- **THEN** the system sets `estado = INACTIVO` and `deleted_at = now()`, does NOT physically delete the record, returns the user with estado=INACTIVO

#### Scenario: Unauthorized user cannot access PII

- **WHEN** a user WITHOUT `usuarios:gestionar` permission sends GET `/api/v1/admin/usuarios/{id}`
- **THEN** the system returns 403 Forbidden

#### Scenario: List users paginated

- **WHEN** an ADMIN sends GET `/api/v1/admin/usuarios` with optional `estado`, `regional` query filters
- **THEN** the system returns a paginated list of users within the tenant with decrypted PII

#### Scenario: PII is never logged

- **WHEN** any operation processes PII fields (dni, cuil, cbu, alias_cbu)
- **THEN** the system MUST NOT log the plaintext values in any log output, error message, or exception detail

### Requirement: EstadoUsuario enum shared

The system SHALL define `EstadoUsuario` as a new enum in `app/models/enums.py` with values `ACTIVO` and `INACTIVO`, sharing the same pattern as `EstadoEntidad`.

#### Scenario: EstadoUsuario values match domain

- **WHEN** a user is created without specifying estado
- **THEN** the default SHALL be `ACTIVO`

#### Scenario: is_active and estado coexist

- **WHEN** a user is created or updated
- **THEN** both `is_active` (True/False) and `estado` (ACTIVO/INACTIVO) SHALL be set consistently: ACTIVO → is_active=True, INACTIVO → is_active=False
