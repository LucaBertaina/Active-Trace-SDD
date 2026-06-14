# audit-log-consulta Specification

## Purpose
Provides the GET /api/v1/audit-log endpoint for querying audit log entries with filtering and pagination, scoped to the current tenant.

## Requirements

### Requirement: GET /api/v1/audit-log SHALL list audit log entries

The system SHALL provide an authenticated endpoint `GET /api/v1/audit-log` that:
1. Requires the `auditoria:consultar` permission via `require_permission("auditoria:consultar")`.
2. Returns paginated audit log entries scoped to the current tenant.
 3. Supports the following optional query parameters:
    - `accion`: Filter by exact action code.
    - `actor_id`: Filter by actor UUID.
    - `desde`: Filter by start datetime (ISO 8601, inclusive).
    - `hasta`: Filter by end datetime (ISO 8601, inclusive).
    - `estado_actividad`: Filter by the actor's user account status (`activo` or `inactivo`). When present, requires a JOIN with `user` table on `audit_log.actor_id = user.id`.
    - `limit`: Maximum records per page (default 50, max 1000).
    - `offset`: Number of records to skip (default 0).
4. Returns entries ordered by `fecha_hora DESC` (most recent first).
5. Each entry SHALL include: `id`, `fecha_hora`, `actor_id`, `impersonado_id`, `materia_id`, `accion`, `detalle`, `filas_afectadas`, `ip`, `user_agent`.
6. The response SHALL include pagination metadata: `total`, `limit`, `offset`.

#### Scenario: List audit log entries without filters

- **WHEN** a user with `auditoria:consultar` calls `GET /api/v1/audit-log`
- **THEN** response status is 200
- **AND** body contains a list of audit log entries ordered by `fecha_hora DESC`
- **AND** body includes `total`, `limit`, `offset` pagination metadata
- **AND** only entries belonging to the current tenant are returned

#### Scenario: Filter by action code

- **WHEN** calling `GET /api/v1/audit-log?accion=CALIFICACIONES_IMPORTAR`
- **THEN** only entries with `accion` equal to `"CALIFICACIONES_IMPORTAR"` are returned

#### Scenario: Filter by date range

- **WHEN** calling `GET /api/v1/audit-log?desde=2026-01-01T00:00:00Z&hasta=2026-06-01T00:00:00Z`
- **THEN** only entries with `fecha_hora` within the range are returned

#### Scenario: Filter by actor

- **WHEN** calling `GET /api/v1/audit-log?actor_id=<uuid>`
- **THEN** only entries where `actor_id` matches are returned

#### Scenario: Filter by active users

- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=activo`
- **THEN** only entries whose actor has `activo=true` are returned
- **AND** entries by inactive users are excluded

#### Scenario: Filter by inactive users

- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=inactivo`
- **THEN** only entries whose actor has `activo=false` are returned

#### Scenario: Combined with other filters

- **WHEN** calling `GET /api/v1/audit-log?estado_actividad=activo&accion=CALIFICACIONES_IMPORTAR`
- **THEN** only entries matching BOTH filters are returned

#### Scenario: Requires auditoria:consultar permission

- **WHEN** a user WITHOUT `auditoria:consultar` calls `GET /api/v1/audit-log`
- **THEN** response status is 403

#### Scenario: Multi-tenant isolation

- **WHEN** users from different tenants call `GET /api/v1/audit-log`
- **THEN** each user sees only their own tenant's entries
- **AND** entries from other tenants are never exposed

#### Scenario: Pagination cap

- **WHEN** calling `GET /api/v1/audit-log?limit=2000`
- **THEN** response returns at most 1000 entries
- **AND** `limit` in pagination metadata reflects the applied cap (1000)
