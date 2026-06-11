## ADDED Requirements

### Requirement: Quick consolidated report per subject
The system SHALL provide a consolidated metrics view for a given subject, showing key academic indicators from the imported data (F2.4).

#### Scenario: Report shows total students
- **WHEN** a user requests the report for a subject
- **THEN** the system SHALL return `total_alumnos` — count of `EntradaPadron` entries in the active padron for that materia

#### Scenario: Report shows detected activities
- **WHEN** a user requests the report
- **THEN** the system SHALL return `actividades_detectadas` — count of unique `actividad_nombre` values in `Calificacion` for that materia

#### Scenario: Report shows approval rate
- **WHEN** a user requests the report
- **THEN** the system SHALL return `tasa_aprobacion` — percentage of approved `Calificacion` records out of total, considering the configured umbral

#### Scenario: Report shows atrasados count
- **WHEN** a user requests the report
- **THEN** the system SHALL return `atrasados_count` — number of students that are atrasados per RN-06

#### Scenario: Report shows informational message when no data
- **WHEN** there are no `Calificacion` records for the given materia
- **THEN** the system SHALL return an informational message indicating no data is available
- **AND** all metrics SHALL be zero or null

#### Scenario: Report guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
