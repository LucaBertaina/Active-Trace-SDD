# materia-grupo-plus Specification

## Purpose
TBD - created by archiving change c-18-liquidaciones-y-honorarios. Update Purpose after archive.
## Requirements
### Requirement: Materia tiene grupo_plus opcional (PA-22)
The system SHALL allow each Materia to have an optional `grupo_plus` field that maps the subject to a salary plus group key, configurable by FINANZAS.

#### Scenario: Create materia with grupo_plus
- **WHEN** creating a Materia via `POST /api/v1/estructura/materias`
- **THEN** the body SHALL accept an optional `grupo_plus` field (string, max 50 chars)

#### Scenario: Update materia grupo_plus
- **WHEN** updating a Materia via `PUT /api/v1/estructura/materias/{id}`
- **THEN** the body SHALL accept `grupo_plus` to set, change, or nullify the value

#### Scenario: Grupo plus is readable in materia detail
- **WHEN** calling `GET /api/v1/estructura/materias/{id}`
- **THEN** the response SHALL include `grupo_plus` field (null if not set)

#### Scenario: Grupo plus is optional (backwards compatible)
- **WHEN** creating or updating a Materia without providing `grupo_plus`
- **THEN** the field SHALL default to null
- **AND** existing materias SHALL have `grupo_plus=null` after migration

