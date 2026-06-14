# panel-acciones-por-dia Specification

## Purpose
Provee un endpoint `GET /api/v1/auditoria/acciones-por-dia` que retorna una serie temporal de actividad agregada por día, permitiendo a supervisores visualizar tendencias de uso del sistema.

## Requirements

### Requirement: GET /api/v1/auditoria/acciones-por-dia SHALL return actions grouped by day

The system SHALL provide an authenticated endpoint `GET /api/v1/auditoria/acciones-por-dia` that:
1. Requires the `auditoria:ver` permission via `require_permission("auditoria:ver")`.
2. Returns a list of `(fecha, total)` entries representing the count of audit log actions per calendar day.
3. Results are scoped to the current tenant.
4. Supports the following optional query parameters:
   - `desde`: Start date (ISO 8601, inclusive, default: 30 days ago).
   - `hasta`: End date (ISO 8601, inclusive, default: now).
   - `materia_id`: Filter by specific materia UUID (if user has access).
   - `actor_id`: Filter by specific actor UUID.
5. Returns entries ordered by `fecha DESC` (most recent first).
6. Applies scope `(propio)` for COORDINADOR — only materias where the user has an Asignacion are included.

#### Scenario: Return actions per day without filters
- **WHEN** a user with `auditoria:ver` calls `GET /api/v1/auditoria/acciones-por-dia`
- **THEN** response status is 200
- **AND** body is a list of objects with `fecha` (YYYY-MM-DD) and `total` (integer)
- **AND** entries cover the last 30 days
- **AND** only entries belonging to the current tenant are included

#### Scenario: Filter by date range
- **WHEN** calling `GET /api/v1/auditoria/acciones-por-dia?desde=2026-01-01&hasta=2026-01-31`
- **THEN** only days within January 2026 are returned
- **AND** each day's count reflects actions within that date range

#### Scenario: Filter by materia
- **WHEN** calling `GET /api/v1/auditoria/acciones-por-dia?materia_id=<uuid>`
- **THEN** only actions linked to that materia are counted

#### Scenario: Filter by actor
- **WHEN** calling `GET /api/v1/auditoria/acciones-por-dia?actor_id=<uuid>`
- **THEN** only actions performed by that actor are counted

#### Scenario: COORDINADOR scope propio filters by assigned materias
- **WHEN** a COORDINADOR calls `GET /api/v1/auditoria/acciones-por-dia`
- **THEN** only actions for materias where the COORDINADOR has an Asignacion are included
- **AND** if the COORDINADOR specifies a `materia_id` outside their scope, it is silently ignored (no error)

#### Scenario: Requires auditoria:ver permission
- **WHEN** a user WITHOUT `auditoria:ver` calls `GET /api/v1/auditoria/acciones-por-dia`
- **THEN** response status is 403

#### Scenario: Multi-tenant isolation
- **WHEN** users from different tenants call `GET /api/v1/auditoria/acciones-por-dia`
- **THEN** each user sees only their own tenant's aggregated data
