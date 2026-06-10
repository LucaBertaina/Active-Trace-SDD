## ADDED Requirements

### Requirement: User model stores encrypted PII fields
The system SHALL extend the `User` model with the following encrypted fields using AES-256 Fernet (`encrypt_value`/`decrypt_value`): `dni`, `cuil`, `cbu`, `alias_cbu`. Each SHALL be stored as `String(255)` nullable at DB level (encrypted value length varies). The system SHALL also add plain-text columns: `banco` (String(100), nullable), `regional` (String(100), nullable), `legajo` (String(50), nullable), `legajo_profesional` (String(50), nullable), `facturador` (Boolean, default false). An `estado` column SHALL be added as enum `EstadoUsuario` with values `ACTIVO` / `INACTIVO`, defaulting to `ACTIVO`.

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
