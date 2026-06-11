## ADDED Requirements

### Requirement: Preview import file (two-step upload)
The system SHALL support a two-step import flow for grade files: first preview the file contents and detected activities, then confirm the import with activity selection.

#### Scenario: Preview detects numeric columns by "(Real)" suffix
- **WHEN** a user uploads a `.xlsx` file exported from the LMS
- **THEN** the system SHALL detect columns whose header ends with `(Real)` as numeric activity columns (RN-01)
- **AND** classify them as `tipo: "numerica"`

#### Scenario: Preview detects textual columns
- **WHEN** a user uploads an LMS export file
- **THEN** the system SHALL detect non-numeric columns (not ending in `(Real)`) that contain activity data as textual activity columns
- **AND** classify them as `tipo: "textual"`

#### Scenario: Preview returns detected activities
- **WHEN** a user uploads a valid file via `POST /api/v1/calificaciones/preview`
- **THEN** the system SHALL return a list of detected activities with:
  - Activity name (column header)
  - Activity type (`numerica` or `textual`)
  - Sample values from the first 5 rows

#### Scenario: Preview returns fila count and pre-validation
- **WHEN** a user uploads a file for preview
- **THEN** the system SHALL return total row count
- **AND** any pre-validation warnings (missing student columns, encoding issues)

#### Scenario: Preview rejects files without student identifier columns
- **WHEN** an uploaded file is missing expected student columns (nombre, apellido(s), email)
- **THEN** the system SHALL return an error listing which required columns are missing

#### Scenario: Preview rejects files without activity columns
- **WHEN** an uploaded file has no detected activity columns (numeric or textual)
- **THEN** the system SHALL return an error indicating no activities were found

#### Scenario: Preview warns on oversized files
- **WHEN** an uploaded file exceeds 10MB or contains more than 10,000 rows
- **THEN** the system SHALL reject with a 400 error

### Requirement: Confirm import with activity selection
The system SHALL allow the user to confirm an import after preview, selecting which activities to include.

#### Scenario: Import creates calificaciones for selected activities
- **WHEN** a user confirms an import via `POST /api/v1/calificaciones/import`
- **AND** specifies a list of `actividades_seleccionadas`
- **THEN** the system SHALL:
  - Re-process only the selected activity columns
  - Match each row to an `EntradaPadron` via email hash
  - Create `Calificacion` records with `origen=Importado`
  - Log audit event `CALIFICACIONES_IMPORTAR` with count of grades imported
  - Return import summary (imported count, skipped count, warnings)

#### Scenario: Import skips unmatched students
- **WHEN** a student in the import file has no matching `EntradaPadron` for the given (materia, cohorte)
- **THEN** the system SHALL skip that row
- **AND** include the student name/email in the import warnings

#### Scenario: Import updates existing calificacion (upsert)
- **WHEN** a grade already exists for the same (entrada_padron_id, actividad)
- **THEN** the system SHALL update the existing record (upsert)
- **AND** set `origen=Importado`

#### Scenario: Import validates materia_id matches file context
- **WHEN** a user specifies a `materia_id` that does not match the file content
- **THEN** the system SHALL verify via the `EntradaPadron` entries that the students belong to the specified materia
- **AND** reject with a validation error if no match is found

### Requirement: Column mapping convention
The system SHALL map spreadsheet columns by normalized name matching for student identification columns.

#### Scenario: Column name normalization
- **WHEN** a file contains student columns named `Alumno`, `Apellidos`, `Correo`
- **THEN** the system SHALL match them to `nombre`, `apellidos`, `email` after case-folding and accent-stripping

#### Scenario: Flexible student column names
- **WHEN** a file contains `Apellido` (singular) or `Apellidos`
- **THEN** the system SHALL accept either variant as the `apellidos` field
- **WHEN** a file contains `Nombre/s` instead of `Alumno`
- **THEN** the system SHALL accept it as the `nombre` field
