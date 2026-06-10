# asignacion-management Specification

## Purpose
Gestión de asignaciones que vinculan un usuario con un rol y contexto académico opcional (materia, carrera, cohorte, comisiones), con vigencia temporal derivada. Las asignaciones determinan los permisos efectivos del usuario en el sistema, reemplazando el mecanismo legacy de `User.roles` JSONB.

## Requirements

### Requirement: Asignacion model with FK constraints

The system SHALL create an `Asignacion` model with columns: `id` (UUID PK), `tenant_id` (UUID FK → tenant.id), `usuario_id` (UUID FK → user.id, NOT NULL), `rol_id` (UUID FK → rol.id, NOT NULL), `materia_id` (UUID FK → materia.id, nullable), `carrera_id` (UUID FK → carrera.id, nullable), `cohorte_id` (UUID FK → cohorte.id, nullable), `comisiones` (ARRAY of TEXT, default empty), `responsable_id` (UUID FK → user.id, nullable), `desde` (DATE, NOT NULL), `hasta` (DATE, nullable). Includes soft delete via `TimeStampedMixin.deleted_at`. All FK relationships SHALL use `ON DELETE RESTRICT`.

#### Scenario: Create assignment with full context

- **WHEN** a COORDINADOR sends POST `/api/v1/admin/usuarios/{usuario_id}/asignaciones` with `rol_id`, `materia_id`, `carrera_id`, `cohorte_id`, `comisiones`, `desde`, `hasta`
- **THEN** the system creates an Asignacion record, returns 201 with the assignment details

#### Scenario: Create assignment with nullable context (tenant-global role)

- **WHEN** an ADMIN sends POST with `rol_id=ADMIN` and no `materia_id`, `carrera_id`, or `cohorte_id`
- **THEN** the system creates an Asignacion with nullable academic context fields

#### Scenario: List user's assignments

- **WHEN** a user with `equipos:asignar` sends GET `/api/v1/admin/usuarios/{usuario_id}/asignaciones`
- **THEN** the system returns all assignments for that user within the tenant, with vigencia derived (Vigente/Vencida computed from `desde`/`hasta` vs current date)

#### Scenario: List all assignments with filters

- **WHEN** a COORDINADOR sends GET `/api/v1/asignaciones` with optional filters `materia_id`, `carrera_id`, `rol_id`, `vigente` (boolean)
- **THEN** the system returns filtered assignments, with computed `estado_vigencia` field

#### Scenario: Update assignment

- **WHEN** a COORDINADOR sends PATCH `/api/v1/asignaciones/{id}` with updated `hasta` date
- **THEN** the system updates and returns the assignment

#### Scenario: Soft-delete assignment

- **WHEN** a COORDINADOR sends DELETE `/api/v1/asignaciones/{id}`
- **THEN** the system sets `deleted_at = now()`, does NOT physically delete

#### Scenario: Cannot assign to non-existent user

- **WHEN** POST `/api/v1/admin/usuarios/{nonexistent_id}/asignaciones` with valid data
- **THEN** the system returns 404 Not Found

### Requirement: Vigencia derived on read

The `estado_vigencia` field SHALL be a computed (not stored) enum value `VIGENTE` or `VENCIDA` based on comparing `desde`/`hasta` with the current date. An assignment is `VIGENTE` when `desde <= today AND (hasta IS NULL OR hasta >= today)`.

#### Scenario: Active assignment is vigente

- **WHEN** today is between `desde` and `hasta`
- **THEN** `estado_vigencia` = `VIGENTE`

#### Scenario: Expired assignment is vencida

- **WHEN** today is after `hasta`
- **THEN** `estado_vigencia` = `VENCIDA`

#### Scenario: Open-ended assignment without hasta is vigente

- **WHEN** `hasta` is NULL and `desde <= today`
- **THEN** `estado_vigencia` = `VIGENTE`
