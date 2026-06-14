# permiso-auditoria-ver Specification

## Purpose
Define el nuevo permiso `auditoria:ver` necesario para acceder al Panel de Interacciones del Sistema (F9.1) y al Log Completo de Auditoría (F9.2), con scope diferenciado según el rol del usuario.

## Requirements

### Requirement: auditoria:ver SHALL be a distinct permission from auditoria:consultar

The system SHALL define a new permission `auditoria:ver` in the permisos catalog that:
1. Controls access to all endpoints under `/api/v1/auditoria/*`.
2. Is distinct from the existing `auditoria:consultar` permission (which controls `GET /api/v1/audit-log`).
3. Is assigned by default to roles: ADMIN, COORDINADOR.
4. Is optionally assignable to FINANZAS based on tenant configuration.
5. Is NOT assigned to PROFESOR, TUTOR, or NEXO by default.

#### Scenario: ADMIN has auditoria:ver
- **WHEN** checking permissions for an ADMIN user
- **THEN** they have the `auditoria:ver` permission

#### Scenario: COORDINADOR has auditoria:ver
- **WHEN** checking permissions for a COORDINADOR user
- **THEN** they have the `auditoria:ver` permission

#### Scenario: PROFESOR does NOT have auditoria:ver
- **WHEN** checking permissions for a PROFESOR user
- **THEN** they do NOT have the `auditoria:ver` permission

### Requirement: auditoria:ver SHALL enforce scope (propio) for COORDINADOR

The system SHALL enforce data scope for the `auditoria:ver` permission:
1. ADMIN: sees all materias and users within the tenant (unrestricted scope).
2. COORDINADOR: sees only data for materias where they have an Asignacion (scope `propio`).
3. FINANZAS: scope depends on the configured permissions (default: unrestricted if they have `auditoria:ver`).

#### Scenario: ADMIN sees all tenant data
- **WHEN** an ADMIN user calls any `/api/v1/auditoria/*` endpoint
- **THEN** the response includes data from all materias in the tenant

#### Scenario: COORDINADOR sees only assigned materias
- **WHEN** a COORDINADOR user calls any `/api/v1/auditoria/*` endpoint
- **THEN** data is limited to materias where the COORDINADOR has an active Asignacion
- **AND** materias where the COORDINADOR has no Asignacion are never included
