## ADDED Requirements

### Requirement: Preview generation

The system SHALL provide a preview endpoint at `POST /api/v1/comunicaciones/preview` that:

- Accepts an `asunto_template` with optional `{{variable}}` placeholders.
- Accepts a `cuerpo_template` with optional `{{variable}}` placeholders.
- Accepts a list of `destinatarios`, each with `template_vars` dict.
- Returns one preview per destinatario with the templates fully substituted.
- Requires guard `comunicacion:enviar`.
- Does NOT persist any data (read-only operation).

#### Scenario: Successful preview with single recipient

- **WHEN** calling POST `/api/v1/comunicaciones/preview` with:
  - `asunto_template`: `"Recordatorio: {{alumno.nombre}} — {{materia.nombre}}"`
  - `cuerpo_template`: `"Hola {{alumno.nombre}} {{alumno.apellido}}, tenés actividades pendientes en {{materia.nombre}}."`
  - `destinatarios`: `[{"entrada_padron_id": "uuid1", "template_vars": {"alumno.nombre": "Juan", "alumno.apellido": "Pérez", "materia.nombre": "Programación I"}}]`
- **THEN** the response SHALL return a 200 status
- **THEN** the response body SHALL contain one preview with:
  - `asunto`: `"Recordatorio: Juan — Programación I"`
  - `cuerpo`: `"Hola Juan Pérez, tenés actividades pendientes en Programación I."`

#### Scenario: Preview with multiple recipients

- **WHEN** calling POST `/api/v1/comunicaciones/preview` with 3 `destinatarios` having different `template_vars`
- **THEN** the response SHALL contain exactly 3 previews
- **THEN** each preview SHALL have the correct substituted values per recipient

#### Scenario: Preview with missing variable leaves placeholder

- **WHEN** `template_vars` does not contain a variable referenced in the template (e.g., `{{alumno.nombre}}` is missing)
- **THEN** the placeholder `{{alumno.nombre}}` SHALL remain as-is in the output

#### Scenario: Preview with no template_vars

- **WHEN** calling preview with no `template_vars` and no placeholders in templates
- **THEN** the asunto and cuerpo SHALL be returned as-is

#### Scenario: Preview requires authentication

- **WHEN** calling POST `/api/v1/comunicaciones/preview` without a valid JWT
- **THEN** the response SHALL be 401

#### Scenario: Preview without comunicacion:enviar returns 403

- **WHEN** calling POST `/api/v1/comunicaciones/preview` with a valid JWT that lacks `comunicacion:enviar`
- **THEN** the response SHALL be 403

#### Scenario: Preview returns ofuscated email for verification

- **WHEN** the preview response includes `destinatario` field
- **THEN** the email SHALL be ofuscated (e.g., `j***@example.com`)
- **THEN** the original full email SHALL NOT be exposed in the response

### Requirement: Template variable resolution

The system SHALL resolve template variables from these sources:

| Variable | Source |
|----------|--------|
| `{{alumno.nombre}}` | `template_vars` dict or `EntradaPadron.nombre` |
| `{{alumno.apellido}}` | `template_vars` dict or `EntradaPadron.apellidos` |
| `{{materia.nombre}}` | `template_vars` dict or `Materia.nombre` |
| `{{docente.nombre}}` | `template_vars` dict or current user's `Usuario.nombre + apellidos` |

The service SHALL resolve vars in order: explicit `template_vars` dict first, then DB lookup, then leave unresolved if not found.

#### Scenario: Variable resolved from explicit vars

- **WHEN** `template_vars` includes `{"alumno.nombre": "María"}`
- **THEN** the system SHALL use `"María"` instead of looking up the database

#### Scenario: Variable resolved from database

- **WHEN** `template_vars` does not include `materia.nombre` but a `materia_id` is provided
- **THEN** the system SHALL look up `Materia.nombre` and use it

#### Scenario: Variable not found in either source

- **WHEN** a variable is neither in `template_vars` nor resolvable from DB
- **THEN** the placeholder SHALL remain as `{{variable}}` in the output
