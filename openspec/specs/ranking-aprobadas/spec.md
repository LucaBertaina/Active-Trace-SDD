## ADDED Requirements

### Requirement: Ranking of approved activities per student
The system SHALL provide a ranking of students ordered by the number of approved activities, from highest to lowest (RN-09). Only students with at least one approved activity SHALL appear in the ranking.

#### Scenario: Ranking sorts by approved count descending
- **WHEN** a user requests the ranking for a subject
- **THEN** the system SHALL return students ordered by `approved_count` from highest to lowest

#### Scenario: Student with zero approved is excluded
- **WHEN** a student has no approved `Calificacion` records (all below umbral or missing)
- **THEN** that student SHALL NOT appear in the ranking (RN-09)

#### Scenario: Student with one or more approved IS included
- **WHEN** a student has at least one approved `Calificacion`
- **THEN** they SHALL appear in the ranking with their `approved_count`

#### Scenario: Ranking includes student info
- **WHEN** the system returns the ranking
- **THEN** each entry SHALL include: student name, surname, comision, approved_count, and total activities count

#### Scenario: Ranking scoped to materia
- **WHEN** a user requests ranking for `materia_id=X`
- **THEN** only students enrolled in that materia's active padron SHALL be considered

#### Scenario: Ranking filtered by cohorte
- **WHEN** a user provides `cohorte_id=Y`
- **THEN** only students in that cohort SHALL be considered

#### Scenario: Ranking guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
