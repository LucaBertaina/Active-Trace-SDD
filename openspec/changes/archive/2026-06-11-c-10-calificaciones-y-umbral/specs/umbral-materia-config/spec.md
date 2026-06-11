## ADDED Requirements

### Requirement: Configure umbral por asignacion
The system SHALL allow users to configure the passing threshold (`umbral_pct`) and approved textual values (`valores_aprobatorios`) for each teaching assignment (`Asignacion`). This configuration determines how `aprobado` is computed for grades in that context.

#### Scenario: Create umbral with default values
- **WHEN** a user creates an `UmbralMateria` for an `Asignacion` without specifying `umbral_pct` or `valores_aprobatorios`
- **THEN** `umbral_pct` SHALL default to 60
- **AND** `valores_aprobatorios` SHALL default to `["Satisfactorio", "Supera lo esperado"]`

#### Scenario: Create umbral with custom threshold
- **WHEN** a user creates an `UmbralMateria` with `umbral_pct` set to 75
- **THEN** the system SHALL store 75 as the threshold for that assignment
- **AND** `aprobado` calculations SHALL use 75% as the passing threshold

#### Scenario: Create umbral with custom valores_aprobatorios
- **WHEN** a user creates an `UmbralMateria` with `valores_aprobatorios` set to `["Aprobado", "Muy bueno", "Excelente"]`
- **THEN** the system SHALL use these values when computing `aprobado` for textual grades in that assignment

#### Scenario: Update existing umbral
- **WHEN** a user updates `umbral_pct` or `valores_aprobatorios` on an existing `UmbralMateria`
- **THEN** the system SHALL update the record
- **AND** all future `aprobado` computations for grades in that assignment SHALL use the new values

#### Scenario: Unique umbral per asignacion
- **WHEN** a user attempts to create a second `UmbralMateria` for the same `asignacion_id`
- **THEN** the system SHALL reject with a unique constraint violation
- **AND** instruct the user to update the existing configuration instead

### Requirement: Default umbral resolution
The system SHALL resolve the effective umbral for a grade when no explicit `UmbralMateria` is configured for the associated assignment.

#### Scenario: No umbral configured uses system default
- **WHEN** computing `aprobado` for a grade whose assignment has no `UmbralMateria`
- **THEN** the system SHALL use `umbral_pct=60` and `valores_aprobatorios=["Satisfactorio", "Supera lo esperado"]`

#### Scenario: Teacher without umbral uses default
- **WHEN** two different teachers have grades for the same materia
- **AND** only one teacher has configured an `UmbralMateria`
- **THEN** the teacher without configuration SHALL use system defaults
- **AND** the configured teacher SHALL use their custom values

### Requirement: Delete umbral reverts to default
The system SHALL allow soft-deletion of an `UmbralMateria` configuration, reverting to system defaults.

#### Scenario: Delete umbral
- **WHEN** a user deletes an `UmbralMateria`
- **THEN** the record SHALL be soft-deleted
- **AND** subsequent `aprobado` computations for that assignment SHALL use system defaults

### Requirement: Audit umbral configuration
The system SHALL log all umbral configuration changes to the audit log.

#### Scenario: Create umbral audits
- **WHEN** a user creates or updates an `UmbralMateria`
- **THEN** the system SHALL register an audit event with code `CALIFICACIONES_IMPORTAR`
- **AND** include the `asignacion_id`, the new `umbral_pct`, and the new `valores_aprobatorios` in the detail
