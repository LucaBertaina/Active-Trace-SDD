# liquidacion-historial Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Historial de liquidaciones cerradas (F10.3)
The system SHALL provide queryable access to historical closed liquidations, filterable by cohorte, periodo, and docente.

#### Scenario: List historical liquidations
- **WHEN** a user with `liquidaciones:ver` calls `GET /api/v1/liquidaciones?cohorte_id={uuid}&estado=Cerrada&periodo=2026-05&limit=50&offset=0`
- **THEN** the system SHALL return a paginated list of closed liquidations for that cohorte and periodo

#### Scenario: Filter historical by docente
- **WHEN** the user adds `usuario_id={uuid}` to the query
- **THEN** the system SHALL return only liquidations for that specific docente

#### Scenario: List includes KPIs
- **WHEN** querying historical liquidations
- **THEN** the response SHALL include the same KPI structure as the preview (total_sin_factura, total_con_factura)

#### Scenario: Empty historial returns empty list
- **WHEN** there are no liquidations matching the filters
- **THEN** the system SHALL return an empty list with KPIs=0

