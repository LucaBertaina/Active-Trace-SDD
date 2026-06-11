## ADDED Requirements

### Requirement: VersionPadron model
The system SHALL store versions of the student roster (padrón) for each (materia, cohorte) pair. Each version represents a complete snapshot of enrolled students at the time of import.

#### Scenario: Create version with active flag
- **WHEN** a new `VersionPadron` is created with `activa=true`
- **THEN** the system sets `activa=false` on any previously active version for the same `(materia_id, cohorte_id)` within the same transaction

#### Scenario: Only one active version per materia×cohorte
- **WHEN** querying active versions for a given `(materia_id, cohorte_id)`
- **THEN** the system SHALL return at most one record

#### Scenario: Version preserves historical data
- **WHEN** a version is deactivated (activa=false)
- **THEN** the version and its entries SHALL remain in the database (soft-delete is not triggered by deactivation)

### Requirement: EntradaPadron model
The system SHALL store individual student entries belonging to a `VersionPadron`. Each entry represents one student enrolled in a course instance.

#### Scenario: Create entry with required fields
- **WHEN** an `EntradaPadron` is created with `nombre`, `apellidos`, `email`, and `version_id`
- **THEN** the system SHALL persist the entry with the email encrypted (AES-256 via Fernet)

#### Scenario: Entry with nullable usuario_id
- **WHEN** an `EntradaPadron` is created for a student who does not yet have a system account
- **THEN** `usuario_id` SHALL be `null`
- **AND** the entry SHALL still be valid and queryable

#### Scenario: Entry email_hash for matching
- **WHEN** an `EntradaPadron` is created
- **THEN** the system SHALL compute and store `email_hash` (SHA-256 of normalized email) alongside the encrypted email

### Requirement: Tenant isolation
All `VersionPadron` and `EntradaPadron` records SHALL be scoped to a `tenant_id`. Queries SHALL automatically filter by tenant.

#### Scenario: Cross-tenant isolation
- **WHEN** querying versions for a materia in tenant A
- **THEN** records belonging to tenant B SHALL NOT appear in results

#### Scenario: Repository tenant scope
- **WHEN** using `VersionPadronRepository` or `EntradaPadronRepository`
- **THEN** the repository SHALL apply `_apply_tenant_scope` by default, inheriting from `BaseRepository`

### Requirement: Soft delete
All `VersionPadron` and `EntradaPadron` records SHALL support soft-delete via `deleted_at` timestamp.

#### Scenario: Soft delete version cascades to entries
- **WHEN** a `VersionPadron` is soft-deleted
- **THEN** all associated `EntradaPadron` records SHALL also be soft-deleted
