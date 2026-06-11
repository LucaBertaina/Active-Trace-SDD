## ADDED Requirements

### Requirement: Vaciar datos de materia
The system SHALL provide an endpoint to delete all padron data for a specific materia, scoped to the current user (RN-04).

#### Scenario: PROFESOR vacates only own data
- **WHEN** a PROFESOR calls `DELETE /api/v1/padron/materia/{materia_id}/vaciar`
- **THEN** the system SHALL soft-delete all `VersionPadron` records for that materia where `cargado_por == current_user.id`
- **AND** cascade soft-delete to all associated `EntradaPadron` records
- **AND** NOT delete versions imported by other users
- **AND** log audit event `PADRON_CARGAR`

#### Scenario: COORDINADOR vacates any materia
- **WHEN** a COORDINADOR calls the vaciar endpoint
- **THEN** the system SHALL soft-delete ALL `VersionPadron` records for that materia (regardless of `cargado_por`)
- **AND** cascade soft-delete to all associated `EntradaPadron`

#### Scenario: Vaciar returns affected count
- **WHEN** the vaciar operation completes
- **THEN** the response SHALL include `versiones_afectadas` and `entradas_afectadas` counts

### Requirement: Vaciar requires confirmation
The system SHALL require explicit confirmation before executing the vaciar operation to prevent accidental data loss.

#### Scenario: Vaciar requires confirm flag
- **WHEN** the vaciar endpoint is called without `confirm=true` query parameter
- **THEN** the system SHALL return `HTTPException(400)` requiring confirmation

#### Scenario: Vaciar is idempotent
- **WHEN** the vaciar endpoint is called twice with the same parameters
- **THEN** the second call SHALL return `versiones_afectadas=0` and `entradas_afectadas=0` (already deleted)

### Requirement: Guard on vaciar endpoint
The system SHALL protect the vaciar endpoint with the `calificaciones:importar` permission.

#### Scenario: Guard on vaciar
- **WHEN** a user without `calificaciones:importar` calls the vaciar endpoint
- **THEN** the system SHALL return `HTTPException(403)`
