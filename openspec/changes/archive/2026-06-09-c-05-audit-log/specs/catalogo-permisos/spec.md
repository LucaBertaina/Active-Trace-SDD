## ADDED Requirements

### Requirement: Seed data — impersonacion:usar permission

The system SHALL seed the following new permission:

| codigo | modulo | accion | descripcion |
|--------|--------|--------|-------------|
| impersonacion:usar | impersonacion | usar | Usar la funcionalidad de impersonación |

This permission SHALL be assigned to the ADMIN role.

#### Scenario: Impersonacion permission exists

- **WHEN** querying the permissions catalog
- **THEN** `impersonacion:usar` is present with modulo `"impersonacion"` and accion `"usar"`

### Requirement: Seed data — auditoria:consultar permission

The system SHALL also seed:

| codigo | modulo | accion | descripcion |
|--------|--------|--------|-------------|
| auditoria:consultar | auditoria | consultar | Consultar el registro de auditoría |

Note: the existing `auditoria:ver` permission in the seed list will be renamed to `auditoria:consultar` for consistency with the naming convention of other permissions. Both codes achieve the same functional purpose — this is a naming alignment.

This permission SHALL be assigned to ADMIN and COORDINADOR roles.

#### Scenario: Auditoria consultar permission exists

- **WHEN** querying the permissions catalog
- **THEN** `auditoria:consultar` is present with modulo `"auditoria"` and accion `"consultar"`
