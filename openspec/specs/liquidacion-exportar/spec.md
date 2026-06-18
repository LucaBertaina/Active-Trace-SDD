# liquidacion-exportar Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Exportar liquidación del período
The system SHALL allow exporting the current liquidation preview or historical data as a downloadable file.

#### Scenario: Export preview as CSV
- **WHEN** a user with `liquidaciones:exportar` calls `GET /api/v1/liquidaciones/exportar?cohorte_id={uuid}&periodo=2026-06&formato=csv`
- **THEN** the system SHALL return a CSV file with columns: Docente, Rol, Comisiones, Base, Plus, Total, EsNexo, ExcluidoFactura

#### Scenario: Export requires liquidaciones:exportar permission
- **WHEN** a user without `liquidaciones:exportar` calls the export endpoint
- **THEN** the system SHALL return `HTTPException(403)`

