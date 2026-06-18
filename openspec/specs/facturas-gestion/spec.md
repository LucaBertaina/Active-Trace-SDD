# facturas-gestion Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Cargar factura (F10.5, RN-40)
The system SHALL allow FINANZAS to register invoices from facturador docentes.

#### Scenario: Create factura
- **WHEN** a user with `liquidaciones:gestionar-facturas` calls `POST /api/v1/facturas` with body `{"usuario_id": "{uuid}", "periodo": "2026-06", "detalle": "Honorarios junio 2026", "referencia_archivo": "facturas/2026-06/docente.pdf", "tamano_kb": 245.5}`
- **THEN** the system SHALL create the Factura with estado=Pendiente
- **AND** set cargada_at to current timestamp

#### Scenario: Create factura without attachment
- **WHEN** the request body has `referencia_archivo` and `tamano_kb` as null
- **THEN** the system SHALL create the Factura successfully (both fields are optional)

#### Scenario: Create factura for non-facturador docente
- **WHEN** the usuario_id references a user with `facturador=false`
- **THEN** the system SHALL return `HTTPException(400)` with message "El usuario no está configurado como facturador"

### Requirement: Cambiar estado de factura (RN-39)
The system SHALL allow changing factura estado between Pendiente and Abonada.

#### Scenario: Mark factura as Abonada
- **WHEN** a user with `liquidaciones:gestionar-facturas` calls `PATCH /api/v1/facturas/{id}/estado` with body `{"estado": "Abonada"}`
- **AND** the factura has estado=Pendiente
- **THEN** the system SHALL set estado=Abonada
- **AND** set abonada_at to current timestamp
- **AND** register `FACTURA_CAMBIAR_ESTADO` in AuditLog

#### Scenario: Cannot change estado from Abonada to Pendiente
- **WHEN** the factura already has estado=Abonada
- **THEN** the system SHALL return `HTTPException(409)` with message "No se puede revertir una factura abonada"

### Requirement: Listar y filtrar facturas
The system SHALL provide a listable, filterable view of all invoices.

#### Scenario: List facturas with filters
- **WHEN** calling `GET /api/v1/facturas?estado=Pendiente&periodo=2026-06&usuario_id={uuid}&limit=50&offset=0`
- **THEN** the system SHALL return a paginated list of matching facturas

#### Scenario: List without filters returns all
- **WHEN** calling `GET /api/v1/facturas`
- **THEN** the system SHALL return all facturas for the tenant, ordered by cargada_at DESC

### Requirement: Ver detalle de factura
The system SHALL provide a detailed view of a single factura.

#### Scenario: Get single factura
- **WHEN** calling `GET /api/v1/facturas/{id}`
- **THEN** the system SHALL return the full factura record

### Requirement: Facturas requires gestionar-facturas permission
- **WHEN** a user without `liquidaciones:gestionar-facturas` calls any factura endpoint
- **THEN** the system SHALL return `HTTPException(403)`

