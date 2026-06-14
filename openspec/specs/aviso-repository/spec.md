## ADDED Requirements

### Requirement: AvisoRepository — base CRUD

The system SHALL define an `AvisoRepository` class that extends `BaseRepository[Aviso]` providing:

- `_model` property returning `Aviso`.
- Constructor accepts `AsyncSession` and optional `tenant_id`.

Standard CRUD methods inherited from `BaseRepository`:
- `get(id)` — get by UUID within tenant scope.
- `list()` — list all non-deleted within tenant scope.
- `create(entity)` — persist a new aviso.
- `update(entity)` — update and flush.
- `delete(entity)` — soft delete (set `deleted_at`).

#### Scenario: Repository creates aviso with tenant scope

- **WHEN** an `Aviso` instance is created via the repository with valid data
- **THEN** the record SHALL be persisted and assigned a UUID
- **THEN** the record SHALL be retrievable via `get()` with its UUID

#### Scenario: Repository returns None for cross-tenant access

- **WHEN** calling `get()` with a UUID from a different tenant
- **THEN** the method SHALL return `None`

### Requirement: AvisoRepository — list avisos visibles for a user

The system SHALL provide a method `list_visibles(usuario_id, roles, materia_ids, cohorte_ids)` that returns avisos visible to a given user, applying the following filters in a single SQL query:

- `tenant_id` matches the repository's tenant scope.
- `activo = true`.
- `deleted_at IS NULL`.
- `inicio_en <= NOW()` (visible window has started).
- `fin_en IS NULL OR fin_en >= NOW()` (visible window has not expired).
- Alcance visibility:
  - `Global` → always included.
  - `PorMateria` → included if `materia_id` is in the user's `materia_ids`.
  - `PorCohorte` → included if `cohorte_id` is in the user's `cohorte_ids`.
  - `PorRol` → included if `rol_destino IS NULL` (all roles) OR the user has at least one role in the comma-separated `rol_destino`.
- Results SHALL be ordered by: severity (Critico first, then Advertencia, then Info), then `orden ASC`, then `inicio_en DESC`.

#### Scenario: User sees global avisos

- **WHEN** calling `list_visibles()` for a user with no materias and no cohortes
- **THEN** the result SHALL include avisos with `alcance = 'Global'`
- **THEN** the result SHALL NOT include avisos with `alcance = 'PorMateria'` or `alcance = 'PorCohorte'`

#### Scenario: User sees materia-scoped avisos

- **WHEN** calling `list_visibles()` for a user with `materia_ids = [M1]`
- **THEN** the result SHALL include avisos with `alcance = 'PorMateria'` and `materia_id = M1`

#### Scenario: User sees cohorte-scoped avisos

- **WHEN** calling `list_visibles()` for a user with `cohorte_ids = [C1]`
- **THEN** the result SHALL include avisos with `alcance = 'PorCohorte'` and `cohorte_id = C1`

#### Scenario: Out-of-window avisos are excluded

- **WHEN** calling `list_visibles()` and an aviso has `inicio_en` in the future
- **THEN** that aviso SHALL NOT be in the result
- **WHEN** calling `list_visibles()` and an aviso has `fin_en` in the past
- **THEN** that aviso SHALL NOT be in the result

#### Scenario: Inactive avisos are excluded

- **WHEN** calling `list_visibles()` and an aviso has `activo = false`
- **THEN** that aviso SHALL NOT be in the result

### Requirement: AvisoRepository — order by severity, then orden, then inicio_en

The system SHALL order visible avisos by:
1. Severity: Crítico (0), Advertencia (1), Info (2).
2. `orden` ASC (lower = higher priority).
3. `inicio_en` DESC (newer first).

#### Scenario: Critico avisos appear first

- **WHEN** calling `list_visibles()` and there are avisos of different severities
- **THEN** avisos with `severidad = 'Critico'` SHALL appear before `Advertencia`, which SHALL appear before `Info`

### Requirement: AvisoRepository — acknowledgment operations

The system SHALL provide methods for acknowledgment:

- `confirmar_ack(aviso_id, usuario_id)` — creates an `AcknowledgmentAviso` record with `confirmado_at = NOW()`. SHALL be idempotent: if the record already exists, return the existing one without error.
- `get_ack_status(aviso_id, usuario_id)` — returns the `AcknowledgmentAviso` record if the user has confirmed, or `None` otherwise.
- `count_acks(aviso_id)` — returns the total number of confirmations for a given aviso.
- `list_acks(aviso_id)` — returns all `AcknowledgmentAviso` records for a given aviso.

#### Scenario: Confirmar_ack creates record

- **WHEN** calling `confirmar_ack(aviso_id, usuario_id)` for the first time
- **THEN** a new `AcknowledgmentAviso` SHALL be created with `confirmado_at` set

#### Scenario: Confirmar_ack is idempotent

- **WHEN** calling `confirmar_ack(aviso_id, usuario_id)` twice with the same parameters
- **THEN** the second call SHALL return the existing record without error

#### Scenario: Get_ack_status returns None for unconfirmed

- **WHEN** calling `get_ack_status(aviso_id, usuario_id)` for an unconfirmed aviso
- **THEN** the method SHALL return `None`

#### Scenario: Count_acks returns correct total

- **WHEN** calling `count_acks(aviso_id)` with 5 confirmations
- **THEN** the method SHALL return `5`
