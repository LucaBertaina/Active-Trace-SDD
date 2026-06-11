## ADDED Requirements

### Requirement: List calificaciones by materia
The system SHALL provide an endpoint to retrieve all grades for a given materia, with optional filtering by student.

#### Scenario: List all grades for materia
- **WHEN** a user calls `GET /api/v1/calificaciones?materia_id=X&cohorte_id=Y`
- **THEN** the system SHALL return all `Calificacion` records for that materia and cohorte
- **AND** include computed `aprobado` status for each grade

#### Scenario: Filter grades by entrada_padron_id
- **WHEN** a user calls `GET /api/v1/calificaciones?entrada_padron_id=Z`
- **THEN** the system SHALL return only grades for that specific student entry

#### Scenario: Filter grades by actividad
- **WHEN** a user calls `GET /api/v1/calificaciones?actividad=N`
- **THEN** the system SHALL return only grades for that specific activity name

#### Scenario: PROFESOR scoped to own materias
- **WHEN** a PROFESOR calls the list endpoint
- **THEN** the system SHALL only return grades for materias where the PROFESOR has an active assignment

#### Scenario: COORDINADOR sees all materias
- **WHEN** a COORDINADOR calls the list endpoint
- **THEN** the system SHALL return grades for any materia in the tenant

### Requirement: Get calificaciones grouped by student
The system SHALL provide a summary view of grades grouped by student for a given materia.

#### Scenario: Grades grouped by student
- **WHEN** a user calls `GET /api/v1/calificaciones/grupo?materia_id=X&cohorte_id=Y`
- **THEN** the system SHALL return grades organized by student (via `EntradaPadron`)
- **AND** include for each student: their personal info, list of grades per activity, and computed `aprobado` per grade

### Requirement: Manual calificacion creation
The system SHALL allow manual creation of individual grades.

#### Scenario: Create manual grade
- **WHEN** a user creates a grade via `POST /api/v1/calificaciones`
- **THEN** `origen` SHALL be set to `Manual`
- **AND** the system SHALL validate that the user has permission `calificaciones:importar` for the materia

#### Scenario: Manual grade requires existing EntradaPadron
- **WHEN** a user creates a manual grade
- **THEN** `entrada_padron_id` SHALL reference an existing active `EntradaPadron`
- **AND** the `EntradaPadron` SHALL belong to the specified `materia_id`

### Requirement: Soft-delete calificacion
The system SHALL allow soft-deletion of individual grades.

#### Scenario: Delete calificacion
- **WHEN** a user deletes a grade via `DELETE /api/v1/calificaciones/{id}`
- **THEN** the record SHALL be soft-deleted
- **AND** the operation SHALL be audited with `CALIFICACIONES_IMPORTAR`
