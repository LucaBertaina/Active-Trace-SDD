# liquidacion-cierre Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Cierre de liquidación (RN-22)
The system SHALL allow closing an open liquidation, making it immutable. Once closed, no modifications are allowed.

#### Scenario: Close liquidacion successfully
- **WHEN** a user with `liquidaciones:cerrar` calls `POST /api/v1/liquidaciones/{liquidacion_id}/cerrar`
- **AND** the liquidacion has estado=Abierta
- **THEN** the system SHALL set estado=Cerrada
- **AND** register `LIQUIDACION_CERRAR` in AuditLog

#### Scenario: Close already closed liquidacion returns error
- **WHEN** the liquidacion already has estado=Cerrada
- **THEN** the system SHALL return `HTTPException(409)` with message "La liquidación ya está cerrada"

#### Scenario: Close non-existent liquidacion returns 404
- **WHEN** the liquidacion_id does not exist or belongs to another tenant
- **THEN** the system SHALL return `HTTPException(404)`

#### Scenario: Cerrar requires liquidaciones:cerrar permission
- **WHEN** a user without `liquidaciones:cerrar` calls the close endpoint
- **THEN** the system SHALL return `HTTPException(403)`

#### Scenario: Closed liquidacion rejects modifications
- **WHEN** any mutation endpoint is called on a liquidacion with estado=Cerrada
- **THEN** the system SHALL return `HTTPException(409)` with message "No se puede modificar una liquidación cerrada"

