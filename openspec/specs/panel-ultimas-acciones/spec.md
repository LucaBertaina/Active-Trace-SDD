# panel-ultimas-acciones Specification

## Purpose
Provee un endpoint `GET /api/v1/auditoria/ultimas-acciones` que retorna las últimas N entradas del log de auditoría (default 200, configurable), con los mismos campos que `audit-log-consulta` más filtro por estado de actividad del usuario.

## Requirements

### Requirement: GET /api/v1/auditoria/ultimas-acciones SHALL return recent audit log entries

The system SHALL provide an authenticated endpoint `GET /api/v1/auditoria/ultimas-acciones` that:
1. Requires the `auditoria:ver` permission via `require_permission("auditoria:ver")`.
2. Returns a list of audit log entries ordered by `fecha_hora DESC` (most recent first).
3. Each entry SHALL include: `id`, `fecha_hora`, `actor_id`, `impersonado_id`, `materia_id`, `accion`, `detalle`, `filas_afectadas`, `ip`, `user_agent`.
4. Results are scoped to the current tenant.
5. Supports the following optional query parameters:
   - `limit`: Maximum entries to return (default 200, max 1000).
   - `desde`: Start datetime (ISO 8601, inclusive).
   - `hasta`: End datetime (ISO 8601, inclusive).
   - `materia_id`: Filter by specific materia UUID.
   - `actor_id`: Filter by specific actor UUID.
   - `estado_actividad`: Filter by user activity status (`activo` or `inactivo`).
6. The response SHALL include pagination metadata: `total`, `limit`, `offset` (offset is always 0 for this endpoint).
7. Applies scope `(propio)` for COORDINADOR — only materias where the user has an Asignacion are included.

#### Scenario: Return last 200 entries by default
- **WHEN** a user with `auditoria:ver` calls `GET /api/v1/auditoria/ultimas-acciones`
- **THEN** response status is 200
- **AND** body contains up to 200 entries ordered by `fecha_hora DESC`
- **AND** body includes `limit=200` in pagination metadata
- **AND** only entries belonging to the current tenant are returned

#### Scenario: Configurable limit
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?limit=50`
- **THEN** response contains up to 50 entries
- **AND** `limit` in metadata reflects 50

#### Scenario: Limit cap at 1000
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?limit=5000`
- **THEN** at most 1000 entries are returned
- **AND** `limit` in metadata reflects the applied cap (1000)

#### Scenario: Filter by date range
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?desde=2026-01-01T00:00:00Z&hasta=2026-06-01T00:00:00Z`
- **THEN** only entries within the range are returned

#### Scenario: Filter by materia
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?materia_id=<uuid>`
- **THEN** only entries for that materia are returned

#### Scenario: Filter by actor
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?actor_id=<uuid>`
- **THEN** only entries by that actor are returned

#### Scenario: Filter by user activity status
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?estado_actividad=activo`
- **THEN** only entries by users whose account is active are returned

#### Scenario: Filter by user activity status inactivo
- **WHEN** calling `GET /api/v1/auditoria/ultimas-acciones?estado_actividad=inactivo`
- **THEN** only entries by users whose account is inactive are returned

#### Scenario: COORDINADOR scope propio filters by assigned materias
- **WHEN** a COORDINADOR calls `GET /api/v1/auditoria/ultimas-acciones`
- **THEN** only entries for materias where the COORDINADOR has an Asignacion are included

#### Scenario: Requires auditoria:ver permission
- **WHEN** a user WITHOUT `auditoria:ver` calls `GET /api/v1/auditoria/ultimas-acciones`
- **THEN** response status is 403

#### Scenario: Multi-tenant isolation
- **WHEN** users from different tenants call `GET /api/v1/auditoria/ultimas-acciones`
- **THEN** each user sees only their own tenant's entries
