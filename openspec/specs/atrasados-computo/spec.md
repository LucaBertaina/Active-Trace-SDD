## ADDED Requirements

### Requirement: Compute atrasados for a subject
The system SHALL compute which students are "atrasados" (behind) for a given subject, career, and cohort, by cross-referencing the active `EntradaPadron` entries against `Calificacion` records and the configured `UmbralMateria` (RN-06).

A student is considered atrasado if they meet ANY of these conditions:
- They have missing activities (no `Calificacion` record for an expected activity name).
- They have a recorded grade that is below the configured passing threshold (`Calificacion.aprobado() = False`).

#### Scenario: Student with all activities approved is NOT atrasado
- **WHEN** a student has `Calificacion` records for all expected activities
- **AND** all grades are above the configured umbral (or in the approved textual values)
- **THEN** the student SHALL NOT appear in the atrasados list

#### Scenario: Student with missing activity IS atrasado
- **WHEN** a student has no `Calificacion` record for one or more expected activities
- **THEN** the student SHALL appear in the atrasados list

#### Scenario: Student with grade below umbral IS atrasado
- **WHEN** a student has a numeric grade below `umbral_pct`
- **THEN** the student SHALL appear in the atrasados list

#### Scenario: Student with non-approved textual grade IS atrasado
- **WHEN** a student has a textual grade NOT in `valores_aprobatorios`
- **THEN** the student SHALL appear in the atrasados list

#### Scenario: Atrasados computed against configured umbral
- **WHEN** a `UmbralMateria` exists for the teaching assignment
- **THEN** the system SHALL use that umbral's `umbral_pct` and `valores_aprobatorios`
- **WHEN** no `UmbralMateria` exists
- **THEN** the system SHALL use the defaults (umbral_pct=60, valores_aprobatorios=["Satisfactorio", "Supera lo esperado"])

#### Scenario: Atrasados list includes student details
- **WHEN** the system returns the atrasados list
- **THEN** each entry SHALL include: student name, email, comision, list of missing activities, list of below-threshold activities, and computed status per activity

#### Scenario: Atrasados filtered by materia
- **WHEN** a user requests atrasados for a specific materia_id
- **THEN** the system SHALL only return students enrolled in that materia's active padron

#### Scenario: Atrasados filtered by comision
- **WHEN** a user provides a comision filter
- **THEN** the system SHALL only return students whose `EntradaPadron.comision` matches the filter

#### Scenario: Atrasados searchable by student name
- **WHEN** a user provides a search query (nombre/apellido)
- **THEN** the system SHALL filter results to students whose name or surname contains the query (case-insensitive)

#### Scenario: Atrasados guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` permission calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
