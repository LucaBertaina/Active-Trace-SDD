## ADDED Requirements

### Requirement: Calificacion model
The system SHALL store individual grades/ratings for each student activity within a course (materia). Each grade belongs to one student (via `EntradaPadron`) and one activity.

#### Scenario: Create calificacion with numeric grade
- **WHEN** a numeric grade is recorded for a student activity via `nota_numerica`
- **THEN** the system SHALL store the grade as a decimal value
- **AND** `nota_textual` SHALL be `null`

#### Scenario: Create calificacion with textual grade
- **WHEN** a textual grade (e.g., "Satisfactorio") is recorded for a student activity via `nota_textual`
- **THEN** the system SHALL store the textual value
- **AND** `nota_numerica` SHALL be `null`

#### Scenario: Nota numerica and nota_textual are mutually exclusive
- **WHEN** attempting to create a `Calificacion` with both `nota_numerica` and `nota_textual` non-null
- **THEN** the system SHALL reject with a constraint violation

#### Scenario: Calificacion references active EntradaPadron
- **WHEN** a `Calificacion` is created
- **THEN** `entrada_padron_id` SHALL reference an existing `EntradaPadron` record
- **AND** the system SHALL verify the referenced `EntradaPadron` belongs to the same `materia_id`

#### Scenario: Calificacion tracks origen
- **WHEN** a `Calificacion` is created via import
- **THEN** `origen` SHALL be set to `Importado`
- **WHEN** a `Calificacion` is created manually via API
- **THEN** `origen` SHALL be set to `Manual`

#### Scenario: Calificacion records who imported it
- **WHEN** a `Calificacion` is created
- **THEN** `cargado_por` SHALL store the `usuario_id` of the user who performed the operation

### Requirement: aprobado as computed property
The system SHALL compute the `aprobado` status dynamically based on the grade and the configured threshold (RN-01, RN-02). It SHALL NOT be stored in the database.

#### Scenario: Numeric grade meets threshold
- **WHEN** a `Calificacion` has `nota_numerica >= umbral_pct` (e.g., 7.0 >= 60% of 10 = 6.0)
- **THEN** `aprobado` SHALL be `true`

#### Scenario: Numeric grade below threshold
- **WHEN** a `Calificacion` has `nota_numerica < umbral_pct` (e.g., 4.0 < 60% of 10 = 6.0)
- **THEN** `aprobado` SHALL be `false`

#### Scenario: Textual grade in approved values
- **WHEN** a `Calificacion` has `nota_textual` that is in the configured `valores_aprobatorios` (e.g., "Satisfactorio")
- **THEN** `aprobado` SHALL be `true`

#### Scenario: Textual grade not in approved values
- **WHEN** a `Calificacion` has `nota_textual` that is NOT in the configured `valores_aprobatorios` (e.g., "No satisfactorio")
- **THEN** `aprobado` SHALL be `false`

#### Scenario: Threshold change affects existing grades
- **WHEN** a user updates the `umbral_pct` for a `UmbralMateria`
- **THEN** the `aprobado` status for all existing `Calificacion` records using that umbral SHALL reflect the new threshold on next query

### Requirement: Tenant isolation
All `Calificacion` records SHALL be scoped to a `tenant_id`. Queries SHALL automatically filter by tenant.

#### Scenario: Cross-tenant isolation
- **WHEN** querying calificaciones for a materia in tenant A
- **THEN** records belonging to tenant B SHALL NOT appear in results

### Requirement: Soft delete
All `Calificacion` and `UmbralMateria` records SHALL support soft-delete via `deleted_at` timestamp.

#### Scenario: Soft delete calificacion
- **WHEN** a `Calificacion` is deleted
- **THEN** the record SHALL be soft-deleted (not physically removed)
- **AND** it SHALL remain queryable with a filter for deleted records
