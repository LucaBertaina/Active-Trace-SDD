# grilla-salarial-abm Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: ABM de SalarioBase (F10.4, RN-31, RN-32)
The system SHALL provide full CRUD for SalarioBase records (base salary per role with temporal validity).

#### Scenario: Create SalarioBase
- **WHEN** a user with `liquidaciones:configurar-salarios` calls `POST /api/v1/salarios/base` with body `{"rol": "PROFESOR", "monto": 1000.00, "desde": "2026-01-01"}`
- **THEN** the system SHALL create the SalarioBase record
- **AND** register `SALARIO_BASE_CREAR` in AuditLog

#### Scenario: List vigente SalarioBase
- **WHEN** calling `GET /api/v1/salarios/base`
- **THEN** the system SHALL return all SalarioBase records for the tenant, ordered by rol, desde

#### Scenario: Update SalarioBase
- **WHEN** calling `PUT /api/v1/salarios/base/{id}` with updated fields
- **THEN** the system SHALL update the record
- **AND** register `SALARIO_BASE_MODIFICAR` in AuditLog

#### Scenario: Delete SalarioBase (soft delete)
- **WHEN** calling `DELETE /api/v1/salarios/base/{id}`
- **THEN** the system SHALL soft-delete the record (set deleted_at)
- **AND** register `SALARIO_BASE_MODIFICAR` in AuditLog

#### Scenario: Create SalarioBase with overlapping vigencia
- **WHEN** creating a SalarioBase for a rol that already has a vigente record for the same period
- **THEN** the system SHALL accept both records (overlapping is allowed; the calculation uses the most specific date range)

### Requirement: ABM de SalarioPlus (F10.4, RN-31, RN-33)
The system SHALL provide full CRUD for SalarioPlus records (additional pay per group × role).

#### Scenario: Create SalarioPlus
- **WHEN** a user with `liquidaciones:configurar-salarios` calls `POST /api/v1/salarios/plus` with body `{"grupo": "PROG", "rol": "PROFESOR", "descripcion": "Programación", "monto": 200.00, "desde": "2026-01-01"}`
- **THEN** the system SHALL create the SalarioPlus record
- **AND** register `SALARIO_PLUS_CREAR` in AuditLog

#### Scenario: List SalarioPlus by grupo
- **WHEN** calling `GET /api/v1/salarios/plus?grupo=PROG&rol=PROFESOR`
- **THEN** the system SHALL return filtered SalarioPlus records

#### Scenario: Update SalarioPlus
- **WHEN** calling `PUT /api/v1/salarios/plus/{id}` with updated fields
- **THEN** the system SHALL update the record
- **AND** register `SALARIO_PLUS_MODIFICAR` in AuditLog

#### Scenario: Grilla requires configurar-salarios permission
- **WHEN** a user without `liquidaciones:configurar-salarios` calls any grilla endpoint
- **THEN** the system SHALL return `HTTPException(403)`

