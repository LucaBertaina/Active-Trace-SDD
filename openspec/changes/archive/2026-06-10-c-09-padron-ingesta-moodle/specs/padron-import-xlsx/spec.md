## ADDED Requirements

### Requirement: Preview import file (two-step upload)
The system SHALL support a two-step import flow: first preview the file contents, then confirm the import.

#### Scenario: Preview parses xlsx file
- **WHEN** a user uploads a `.xlsx` file via `POST /api/v1/padron/preview`
- **THEN** the system SHALL detect columns: `nombre`, `apellidos` (or `apellido`), `email`, `comision` (optional), `regional` (optional)
- **AND** return a preview with detected columns, first 20 rows, total row count, and any warnings

#### Scenario: Preview parses csv file
- **WHEN** a user uploads a `.csv` file via `POST /api/v1/padron/preview`
- **THEN** the system SHALL auto-detect delimiter (comma, semicolon, tab) and encoding (UTF-8, Latin-1)
- **AND** return a preview with detected columns, first 20 rows, total row count, and warnings

#### Scenario: Preview detects missing required columns
- **WHEN** an uploaded file is missing required columns (`nombre`, `apellidos`, `email`)
- **THEN** the system SHALL return an error listing which required columns are missing

#### Scenario: Preview warns on invalid emails
- **WHEN** an uploaded file contains rows with invalid email formats
- **THEN** the system SHALL include warnings in the preview response listing the offending rows

#### Scenario: Preview rejects oversized files
- **WHEN** an uploaded file exceeds 10MB or contains more than 10,000 rows
- **THEN** the system SHALL reject the upload with a 400 error

### Requirement: Confirm import
The system SHALL allow the user to confirm an import after preview, creating a new active `VersionPadron` with all `EntradaPadron` entries.

#### Scenario: Import creates version and entries
- **WHEN** a user confirms an import via `POST /api/v1/padron/import` with `materia_id`, `cohorte_id`, and the file reference
- **THEN** the system SHALL:
  - Create a new `VersionPadron` (activa=true)
  - Bulk insert all `EntradaPadron` entries (batch of 500)
  - Deactivate any previously active version for the same (materia, cohorte)
  - Log audit event `PADRON_CARGAR` with row count

#### Scenario: Import deduplicates within same version
- **WHEN** the same email appears multiple times in the import file
- **THEN** the system SHALL include a warning in the response
- **AND** all rows SHALL still be imported (duplicates are flagged, not rejected)

#### Scenario: Import without usuario_id works
- **WHEN** an imported student has no matching `Usuario` in the system
- **THEN** `EntradaPadron.usuario_id` SHALL be set to `null`
- **AND** the import SHALL complete successfully

### Requirement: Column mapping convention
The system SHALL map spreadsheet columns by normalized name matching.

#### Scenario: Column name normalization
- **WHEN** a file contains columns named `Nombre`, `APELLIDOS`, `Email`, `Comisión`, `Regional`
- **THEN** the system SHALL match them to `nombre`, `apellidos`, `email`, `comision`, `regional` after case-folding and accent-stripping

#### Scenario: Flexible apellido column
- **WHEN** a file contains a column named `apellido` (singular) instead of `apellidos`
- **THEN** the system SHALL accept it as the `apellidos` field
