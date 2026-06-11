## ADDED Requirements

### Requirement: Export uncorrected TP assignments
The system SHALL cross-reference the finalización report (imported in C-10) with existing `Calificacion` records to identify assignments that are finished by the student but have no grade recorded (RN-07). Only textual-scaled activities SHALL be included (RN-08). The result SHALL be downloadable as an `.xlsx` file (F2.6).

#### Scenario: Export identifies finished assignments without grade
- **WHEN** a user requests the export for a subject
- **THEN** the system SHALL cross-reference the last imported finalización report with existing `Calificacion` records
- **AND** return activities marked as "Finalizado" in the report that have no matching `Calificacion` record

#### Scenario: Only textual activities included
- **WHEN** building the export
- **THEN** the system SHALL only include activities that use textual grading scale (RN-08)
- **AND** numeric-scale activities SHALL be excluded

#### Scenario: Export includes student and activity details
- **WHEN** the export is generated
- **THEN** each row SHALL include: student name, surname, comision, email, actividad_nombre, and fecha_finalizacion (from the report)

#### Scenario: Export as downloadable .xlsx
- **WHEN** the user requests the export
- **THEN** the system SHALL return a downloadable `.xlsx` file
- **AND** the filename SHALL follow the pattern `tps_sin_corregir_{materia_id}_{timestamp}.xlsx`

#### Scenario: No data message when no uncorrected TPs
- **WHEN** there are no uncorrected textual activities
- **THEN** the system SHALL return an informational message instead of an empty file

#### Scenario: Export guard requires atrasados:ver
- **WHEN** a user without `atrasados:ver` calls the endpoint
- **THEN** the system SHALL return 403 Forbidden
