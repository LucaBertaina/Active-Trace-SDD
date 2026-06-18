# liquidacion-calculo Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Cálculo automático de liquidación mensual (RN-21, RN-33, RN-34, RN-37)
The system SHALL calculate liquidations for all active docentes in a given (cohorte, periodo), applying the formula: `Total = Base(rol vigente al mes) + Σ(Plus(grupo_materia, rol) × N_comisiones)`.

#### Scenario: Calculate liquidations for a cohorte and periodo
- **WHEN** a user with `liquidaciones:calcular` calls `POST /api/v1/liquidaciones/calcular` with body `{"cohorte_id": "{uuid}", "periodo": "2026-06"}`
- **THEN** the system SHALL:
  - Find all active asignaciones in that cohorte for the periodo
  - For each docente: find vigente SalarioBase for their rol
  - For each comision: find Materia.grupo_plus, match to vigente SalarioPlus.grupo by rol
  - Create Liquidacion records with estado=Abierta
  - Return the list of created liquidaciones

#### Scenario: Liquidacion total calculation (RN-34)
- **WHEN** a PROFESOR has SalarioBase=1000, and 2 comisiones of group "PROG" with SalarioPlus=200, and 1 comision of group "BD" with SalarioPlus=150
- **THEN** the system SHALL calculate: monto_base=1000, monto_plus=(200×2)+(150×1)=550, total=1550

#### Scenario: Docente facturante excluded from liquidacion (RN-35)
- **WHEN** a docente has `facturador=true` in their Usuario profile
- **THEN** the system SHALL create a Liquidacion with `excluido_por_factura=true`
- **AND** the monto_base SHALL be 0, monto_plus SHALL be 0, total SHALL be 0

#### Scenario: Materia without grupo_plus generates no plus
- **WHEN** a docente has a comision for a Materia where `grupo_plus IS NULL`
- **THEN** that comision SHALL NOT contribute to monto_plus

#### Scenario: No vigente SalarioBase for rol
- **WHEN** a docente's rol has no vigente SalarioBase for the given periodo
- **THEN** the system SHALL create the liquidacion with monto_base=0
- **AND** SHALL include a warning in the response

#### Scenario: Calculate logs audit event
- **WHEN** the calculate operation completes
- **THEN** the system SHALL register `LIQUIDACION_CALCULAR` in AuditLog with count of liquidaciones created

#### Scenario: Calculate requires liquidaciones:calcular permission
- **WHEN** a user without `liquidaciones:calcular` calls the calculate endpoint
- **THEN** the system SHALL return `HTTPException(403)`

