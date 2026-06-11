## ADDED Requirements

### Requirement: On-demand Moodle sync
The system SHALL provide an endpoint to trigger an immediate Moodle sync for a specific materia.

#### Scenario: Sync on-demand creates version from Moodle
- **WHEN** a user calls `POST /api/v1/padron/sync-moodle` with `materia_id` and `cohorte_id`
- **THEN** the system SHALL:
  - Call `MoodleClient.get_enrolled_users(course_id=moodle_id)` where `moodle_id` comes from the materia's configuration
  - Map each enrolled user to an `EntradaPadron`
  - Create a new `VersionPadron` (activa=true)
  - Deactivate previous active version
  - Log audit `PADRON_CARGAR` with source `"moodle_sync"`
  - Return the created version info

#### Scenario: Sync on-demand returns 502 on Moodle error
- **WHEN** the Moodle WS call fails after all retries
- **THEN** the system SHALL return `HTTPException(502)` with a descriptive error message

#### Scenario: Sync on-demand respects guard
- **WHEN** a user without `calificaciones:importar` permission calls the endpoint
- **THEN** the system SHALL return `HTTPException(403)`

### Requirement: Scheduled nocturnal sync
The system SHALL periodically sync padrón data from Moodle for all configured tenants.

#### Scenario: Worker syncs all tenants at interval
- **WHEN** the worker's scheduled task runs (default every 6 hours)
- **THEN** the system SHALL:
  - Iterate over all tenants that have `MOODLE_WS_URL` and `MOODLE_WS_TOKEN` configured
  - For each tenant, iterate over active materias
  - For each materia, call Moodle WS and update/create version
  - Skip materias modified by a human in the last 24 hours

#### Scenario: Worker logs errors per materia
- **WHEN** a Moodle call fails for a specific materia during nocturnal sync
- **THEN** the worker SHALL log the error and continue with the next materia
- **AND** not fail the entire sync cycle

### Requirement: Manual fallback
If Moodle WS is not configured or unavailable, the system SHALL allow manual `.xlsx`/`.csv` import as fallback.

#### Scenario: Fallback when Moodle not configured
- **WHEN** a tenant has no `MOODLE_WS_URL` or `MOODLE_WS_TOKEN`
- **THEN** the sync endpoint SHALL return an error explaining that Moodle is not configured
- **AND** the user SHALL still be able to import manually via the xlsx/csv flow
