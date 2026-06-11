## ADDED Requirements

### Requirement: Aggregated final grades per student
The system SHALL aggregate all activities and compute a final grade for each student in a given subject, ready for export or formal recording (F2.5).

#### Scenario: Final grade aggregates all activities
- **WHEN** a user requests final grades for a subject
- **THEN** the system SHALL return one entry per student
- **AND** each entry SHALL include: student name, surname, comision, list of individual activity grades with approval status, and a computed final score

#### Scenario: Final score computation
- **WHEN** computing the final score
- **THEN** the system SHALL average all numeric grades for that student
- **AND** for textual grades, SHALL treat approved textual values as 100% and non-approved as 0%

#### Scenario: Final grade includes per-activity detail
- **WHEN** the system returns final grades
- **THEN** each entry SHALL include a breakdown of every activity with: actividad_nombre, nota, es_numerica, and aprobado

#### Scenario: Final grade scoped by materia and cohorte
- **WHEN** a user provides `materia_id` and `cohorte_id`
- **THEN** only students in that subject and cohort SHALL appear

#### Scenario: Final grade guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
