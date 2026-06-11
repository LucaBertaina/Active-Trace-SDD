## ADDED Requirements

### Requirement: Student tracking monitor (tutor/professor view)
The system SHALL provide a filtered view of activity status for students assigned to the current user (via active teaching assignments). Available filters: materia, comision, free search by student, activity, and minimum completed activities (F2.8).

#### Scenario: Monitor shows only user's assigned students
- **WHEN** a TUTOR or PROFESOR accesses the tracking monitor
- **THEN** the system SHALL only return students enrolled in subjects where the user has an active `Asignacion` (assignment)
- **AND** each entry SHALL include: student name, surname, email, comision, materia, and overall status

#### Scenario: Status computed per student
- **WHEN** computing student status
- **THEN** status SHALL be one of: "Al día", "Atrasado", or "Sin datos" (same definition as general monitor)

#### Scenario: Filter by materia
- **WHEN** a user provides a `materia_id` filter
- **THEN** only students in that materia (and where user is assigned) SHALL appear

#### Scenario: Filter by comision
- **WHEN** a user provides a `comision` filter
- **THEN** only students matching the comision SHALL appear

#### Scenario: Free search by student name
- **WHEN** a user provides a `search` query
- **THEN** the system SHALL filter by name/surname (case-insensitive)

#### Scenario: Filter by minimum approved activities
- **WHEN** a user provides a `minimo_aprobadas` integer
- **THEN** only students with at least that many approved activities SHALL appear

#### Scenario: No "regional" filter in tutor/professor view
- **WHEN** a TUTOR or PROFESOR accesses the tracking monitor
- **THEN** the system SHALL NOT provide a "regional" filter option

### Requirement: Student tracking monitor (coordination/admin view with date range)
The system SHALL extend the F2.8 view for COORDINADOR and ADMIN roles by adding a date range filter (F2.9).

#### Scenario: Coordination view includes date range filter
- **WHEN** a COORDINADOR or ADMIN accesses the tracking monitor
- **THEN** they SHALL have all filters from F2.8
- **AND** additionally a `fecha_desde` and `fecha_hasta` filter to scope the analysis period

#### Scenario: Date range filters by import date
- **WHEN** a date range is provided
- **THEN** the system SHALL only include `Calificacion` records where `importado_at` falls within the range

#### Scenario: Results are paginated
- **WHEN** the monitor returns results
- **THEN** the system SHALL paginate with default limit of 50 and maximum of 200

#### Scenario: Tracking monitor guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
