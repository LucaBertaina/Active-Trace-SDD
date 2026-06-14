# panel-estado-comunicaciones Specification

## Purpose
Provee un endpoint `GET /api/v1/auditoria/estado-comunicaciones` que retorna la distribución de estados de comunicaciones (Pendiente/Enviando/Enviado/Error/Cancelado) agrupada por docente y materia, para supervisar la salud del módulo de comunicaciones.

## Requirements

### Requirement: GET /api/v1/auditoria/estado-comunicaciones SHALL return communication status distribution

The system SHALL provide an authenticated endpoint `GET /api/v1/auditoria/estado-comunicaciones` that:
1. Requires the `auditoria:ver` permission via `require_permission("auditoria:ver")`.
2. Returns a list of entries grouped by `(enviado_por, materia_id, estado)` with a count of communications in each group.
3. Sources data from the `comunicacion` table (the source of truth for communication state).
4. Results are scoped to the current tenant.
5. Supports the following optional query parameters:
   - `desde`: Start date (ISO 8601, inclusive, filters by created_at/comunicacion fecha).
   - `hasta`: End date (ISO 8601, inclusive).
   - `materia_id`: Filter by specific materia UUID.
   - `enviado_por`: Filter by specific sender UUID.
6. Returns entries ordered by `enviado_por` then `materia_id` then `estado`.
7. Applies scope `(propio)` for COORDINADOR — only materias where the user has an Asignacion are included.

#### Scenario: Return status distribution without filters
- **WHEN** a user with `auditoria:ver` calls `GET /api/v1/auditoria/estado-comunicaciones`
- **THEN** response status is 200
- **AND** body is a list of objects with `enviado_por`, `materia_id`, `estado`, and `total`
- **AND** only entries belonging to the current tenant are included

#### Scenario: Filter by date range
- **WHEN** calling `GET /api/v1/auditoria/estado-comunicaciones?desde=2026-01-01&hasta=2026-03-31`
- **THEN** only communications created within that range are included

#### Scenario: Filter by materia
- **WHEN** calling `GET /api/v1/auditoria/estado-comunicaciones?materia_id=<uuid>`
- **THEN** only communications for that materia are included

#### Scenario: Filter by sender
- **WHEN** calling `GET /api/v1/auditoria/estado-comunicaciones?enviado_por=<uuid>`
- **THEN** only communications initiated by that user are included

#### Scenario: COORDINADOR scope propio filters by assigned materias
- **WHEN** a COORDINADOR calls `GET /api/v1/auditoria/estado-comunicaciones`
- **THEN** only communications for materias where the COORDINADOR has an Asignacion are included

#### Scenario: Requires auditoria:ver permission
- **WHEN** a user WITHOUT `auditoria:ver` calls `GET /api/v1/auditoria/estado-comunicaciones`
- **THEN** response status is 403

#### Scenario: Multi-tenant isolation
- **WHEN** users from different tenants call `GET /api/v1/auditoria/estado-comunicaciones`
- **THEN** each user sees only their own tenant's data
