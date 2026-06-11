## ADDED Requirements

### Requirement: List versions
The system SHALL provide an endpoint to list `VersionPadron` records for a given materia.

#### Scenario: List versions for materia
- **WHEN** a user calls `GET /api/v1/padron/versiones?materia_id=X&cohorte_id=Y`
- **THEN** the system SHALL return all versions for that (materia, cohorte) within the user's tenant
- **AND** mark which version is currently active

#### Scenario: PROFESOR sees only own materias
- **WHEN** a user with role PROFESOR calls the list endpoint
- **THEN** the system SHALL only return versions for materias where the user has an active `Asignacion`
- **AND** filter by `cargado_por == usuario_actual` (the PROFESOR only sees versions they imported)

#### Scenario: COORDINADOR sees all materias
- **WHEN** a user with role COORDINADOR calls the list endpoint
- **THEN** the system SHALL return versions for any materia in the tenant

### Requirement: View version detail
The system SHALL provide an endpoint to view the entries of a specific version.

#### Scenario: Get version with entries
- **WHEN** a user calls `GET /api/v1/padron/versiones/{version_id}`
- **THEN** the system SHALL return the version metadata
- **AND** paginated list of `EntradaPadron` entries (decrypted email for display)
- **AND** indicate if each entry has a linked `usuario_id`

#### Scenario: Access denied for unauthorized materia
- **WHEN** a PROFESOR calls the endpoint for a version belonging to a materia they are not assigned to
- **THEN** the system SHALL return `HTTPException(403)`

### Requirement: Activate version
The system SHALL provide an endpoint to manually activate a specific version.

#### Scenario: Activate version deactivates others
- **WHEN** a user calls `POST /api/v1/padron/versiones/{version_id}/activar`
- **THEN** the system SHALL set `activa=true` on the specified version
- **AND** set `activa=false` on all other versions for the same (materia, cohorte)
- **AND** log audit event `PADRON_CARGAR`

### Requirement: Preview file endpoint
The system SHALL provide `POST /api/v1/padron/preview` for the two-step import flow (detailed in `padron-import-xlsx` spec).

#### Scenario: Guard on preview endpoint
- **WHEN** a user without `calificaciones:importar` calls the preview endpoint
- **THEN** the system SHALL return `HTTPException(403)`

### Requirement: Import confirm endpoint
The system SHALL provide `POST /api/v1/padron/import` to confirm an import (detailed in `padron-import-xlsx` spec).

#### Scenario: Guard on import endpoint
- **WHEN** a user without `calificaciones:importar` calls the import endpoint
- **THEN** the system SHALL return `HTTPException(403)`
