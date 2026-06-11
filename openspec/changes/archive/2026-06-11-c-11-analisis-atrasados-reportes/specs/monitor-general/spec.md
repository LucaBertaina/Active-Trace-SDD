## ADDED Requirements

### Requirement: General activity monitor (coordination/admin view)
The system SHALL provide a cross-cutting view of ALL students across the tenant with their activity status, filterable by subject, regional, comision, free search by student name, and activity status (F2.7).

#### Scenario: Monitor shows all tenant students
- **WHEN** a COORDINADOR or ADMIN accesses the general monitor
- **THEN** the system SHALL return students from ALL subjects the user has access to in the tenant
- **AND** each entry SHALL include: student name, surname, email, comision, regional, materia, and overall status

#### Scenario: Status is computed per student
- **WHEN** the monitor computes student status
- **THEN** status SHALL be one of: "Al día" (all activities approved), "Atrasado" (missing or below umbral per RN-06), or "Sin datos" (no Calificacion records)

#### Scenario: Filter by materia
- **WHEN** a user provides a `materia_id` filter
- **THEN** only students enrolled in that materia SHALL appear

#### Scenario: Filter by regional
- **WHEN** a user provides a `regional` filter
- **THEN** only students whose `EntradaPadron.regional` matches SHALL appear

#### Scenario: Filter by comision
- **WHEN** a user provides a `comision` filter
- **THEN** only students whose `EntradaPadron.comision` matches SHALL appear

#### Scenario: Free search by student name
- **WHEN** a user provides a `search` query
- **THEN** the system SHALL filter students whose name or surname contains the query (case-insensitive)

#### Scenario: Filter by activity status
- **WHEN** a user provides an `estado` filter (e.g., "atrasado", "al_dia")
- **THEN** only students matching that status SHALL appear

#### Scenario: Results are paginated
- **WHEN** the monitor returns results
- **THEN** the system SHALL paginate with a default limit of 50 and maximum of 200
- **AND** include total count for the current filter set

#### Scenario: Monitor supports export
- **WHEN** a user requests export
- **THEN** the system SHALL generate an `.xlsx` download of the current filtered view

#### Scenario: Monitor supports clear filters
- **WHEN** a user clears filters
- **THEN** the system SHALL return the unfiltered full view

#### Scenario: General monitor guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
