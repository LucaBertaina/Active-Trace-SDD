# liquidacion-vista Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Vista previa de liquidación del período
The system SHALL provide a preview of calculated liquidations for a given (cohorte, periodo) combination, showing Base + Plus + Total per docente, WITHOUT persisting any records.

#### Scenario: FINANZAS requests liquidacion preview
- **WHEN** a user with `liquidaciones:ver` calls `GET /api/v1/liquidaciones/preview?cohorte_id={uuid}&periodo=2026-06`
- **THEN** the system SHALL return a list of calculated liquidations with fields: usuario_id, nombre, apellidos, rol, comisiones, monto_base, monto_plus, total, es_nexo, excluido_por_factura
- **AND** the system SHALL NOT persist any records to the database

#### Scenario: Preview excludes facturantes from total
- **WHEN** the preview is calculated
- **THEN** docentes with `facturador=true` SHALL appear in the list with `excluido_por_factura=true`
- **AND** their total SHALL NOT be included in the KPI "Total sin factura"

#### Scenario: Preview shows NEXO separated
- **WHEN** the preview includes NEXO-role liquidations
- **THEN** they SHALL be flagged with `es_nexo=true`
- **AND** their totals SHALL be included in the grand total

#### Scenario: Preview returns KPIs
- **WHEN** the preview is calculated
- **THEN** the response SHALL include KPIs: `total_sin_factura`, `total_con_factura`, `cantidad_docentes_no_factura`, `cantidad_docentes_factura`

#### Scenario: Preview requires valid periodo format
- **WHEN** the `periodo` parameter is not in `YYYY-MM` format
- **THEN** the system SHALL return `HTTPException(422)` with validation error

#### Scenario: Preview requires liquidaciones:ver permission
- **WHEN** a user without `liquidaciones:ver` calls the preview endpoint
- **THEN** the system SHALL return `HTTPException(403)`

### Requirement: Vista de detalle individual de liquidación
The system SHALL provide a detailed view of a single liquidacion record.

#### Scenario: Get single liquidacion
- **WHEN** a user with `liquidaciones:ver` calls `GET /api/v1/liquidaciones/{liquidacion_id}`
- **THEN** the system SHALL return the full liquidacion record with all fields

#### Scenario: Get non-existent liquidacion returns 404
- **WHEN** the liquidacion_id does not exist or belongs to another tenant
- **THEN** the system SHALL return `HTTPException(404)`

