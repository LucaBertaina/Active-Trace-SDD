# panel-interacciones Specification

## Purpose
Provee un endpoint `GET /api/v1/auditoria/interacciones` que retorna métricas de uso del sistema agrupadas por docente, materia y tipo de acción, permitiendo identificar patrones de actividad.

## Requirements

### Requirement: GET /api/v1/auditoria/interacciones SHALL return usage metrics by docente x materia

The system SHALL provide an authenticated endpoint `GET /api/v1/auditoria/interacciones` that:
1. Requires the `auditoria:ver` permission via `require_permission("auditoria:ver")`.
2. Returns a list of entries grouped by `(actor_id, materia_id, accion)` with a count of audit log entries in each group.
3. Sources data from the `audit_log` table.
4. Results are scoped to the current tenant.
5. Supports the following optional query parameters:
   - `desde`: Start datetime (ISO 8601, inclusive).
   - `hasta`: End datetime (ISO 8601, inclusive).
   - `materia_id`: Filter by specific materia UUID.
   - `actor_id`: Filter by specific actor UUID.
6. Returns entries ordered by `actor_id` then `materia_id` then `total` DESC.
7. Applies scope `(propio)` for COORDINADOR — only materias where the user has an Asignacion are included.

#### Scenario: Return interactions without filters
- **WHEN** a user with `auditoria:ver` calls `GET /api/v1/auditoria/interacciones`
- **THEN** response status is 200
- **AND** body is a list of objects with `actor_id`, `materia_id`, `accion`, and `total`
- **AND** only entries belonging to the current tenant are included

#### Scenario: Filter by date range
- **WHEN** calling `GET /api/v1/auditoria/interacciones?desde=2026-01-01T00:00:00Z&hasta=2026-06-01T00:00:00Z`
- **THEN** only actions within the date range are included

#### Scenario: Filter by materia
- **WHEN** calling `GET /api/v1/auditoria/interacciones?materia_id=<uuid>`
- **THEN** only actions for that materia are included

#### Scenario: Filter by actor
- **WHEN** calling `GET /api/v1/auditoria/interacciones?actor_id=<uuid>`
- **THEN** only actions performed by that actor are included

#### Scenario: COORDINADOR scope propio filters by assigned materias
- **WHEN** a COORDINADOR calls `GET /api/v1/auditoria/interacciones`
- **THEN** only actions for materias where the COORDINADOR has an Asignacion are included

#### Scenario: Requires auditoria:ver permission
- **WHEN** a user WITHOUT `auditoria:ver` calls `GET /api/v1/auditoria/interacciones`
- **THEN** response status is 403

#### Scenario: Multi-tenant isolation
- **WHEN** users from different tenants call `GET /api/v1/auditoria/interacciones`
- **THEN** each user sees only their own tenant's data
