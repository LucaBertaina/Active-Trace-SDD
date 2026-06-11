## ADDED Requirements

### Requirement: Import completion report to detect ungraded submissions
The system SHALL accept a completion report file from the LMS (F1.2) and cross-reference it with existing grades to identify submissions that are completed/finalized by the student but not yet graded.

#### Scenario: Preview completion report
- **WHEN** a user uploads a completion report file via `POST /api/v1/calificaciones/preview-finalizacion`
- **THEN** the system SHALL parse the file and detect:
  - Student identifier columns (nombre, apellidos, email)
  - Activity columns with completion status

#### Scenario: Detect ungraded submissions
- **WHEN** the system processes a completion report
- **THEN** it SHALL cross-reference each (student, activity) pair against existing `Calificacion` records
- **AND** identify pairs where:
  - The activity is marked as completed/finalized in the report
  - No `Calificacion` exists for that (entrada_padron_id, actividad)
- **AND** return them as "possible ungraded submissions"

#### Scenario: Only textual activities in ungraded report (RN-08)
- **WHEN** identifying ungraded submissions
- **THEN** the system SHALL only include activities of textual type (qualitative scale) per RN-08
- **AND** exclude numeric activities (where no grade equals "not submitted")

#### Scenario: Completion report response format
- **WHEN** a user previews a completion report
- **THEN** the system SHALL return:
  - List of possible ungraded submissions: { estudiante, actividad, fecha_finalizacion }
  - Total count of ungraded submissions found
  - Warnings for unmatched students (no `EntradaPadron` found)

#### Scenario: Textual-only filter for ungraded detection
- **WHEN** the system processes the completion report
- **THEN** it SHALL apply RN-08: only textual activities are candidates for "ungraded"
- **AND** numeric activities with a missing grade SHALL NOT be included (they are considered "not submitted")
