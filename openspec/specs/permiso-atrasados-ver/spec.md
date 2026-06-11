## ADDED Requirements

### Requirement: New permission atrasados:ver
The system SHALL define a new permission `atrasados:ver` in the RBAC permission catalog.

#### Scenario: Permission exists in catalog
- **WHEN** the system initializes a tenant
- **THEN** the `atrasados:ver` permission SHALL be available in the permission catalog

### Requirement: Permission assigned to roles
The `atrasados:ver` permission SHALL be assigned to the following roles by default: TUTOR, PROFESOR, COORDINADOR, ADMIN, NEXO.

#### Scenario: TUTOR has atrasados:ver
- **WHEN** a user with role TUTOR is authenticated
- **THEN** they SHALL have the `atrasados:ver` permission

#### Scenario: PROFESOR has atrasados:ver
- **WHEN** a user with role PROFESOR is authenticated
- **THEN** they SHALL have the `atrasados:ver` permission

#### Scenario: COORDINADOR has atrasados:ver
- **WHEN** a user with role COORDINADOR is authenticated
- **THEN** they SHALL have the `atrasados:ver` permission

#### Scenario: ADMIN has atrasados:ver
- **WHEN** a user with role ADMIN is authenticated
- **THEN** they SHALL have the `atrasados:ver` permission

#### Scenario: NEXO has atrasados:ver
- **WHEN** a user with role NEXO is authenticated
- **THEN** they SHALL have the `atrasados:ver` permission

#### Scenario: FINANZAS does NOT have atrasados:ver
- **WHEN** a user with role FINANZAS is authenticated
- **THEN** they SHALL NOT have the `atrasados:ver` permission

#### Scenario: ALUMNO does NOT have atrasados:ver
- **WHEN** a user with role ALUMNO is authenticated
- **THEN** they SHALL NOT have the `atrasados:ver` permission
