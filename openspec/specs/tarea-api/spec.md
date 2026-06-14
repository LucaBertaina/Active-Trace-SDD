## ADDED Requirements

### Requirement: Pydantic schemas for Tarea

The system SHALL provide the following Pydantic v2 schemas in `app/schemas/tarea.py` with `extra='forbid'`:

- `TareaCreateSchema`: fields `materia_id` (UUID | None), `asignado_a` (UUID), `descripcion` (str), `contexto_id` (UUID | None)
- `TareaUpdateSchema`: fields `asignado_a` (UUID | None), `estado` (EstadoTarea | None) — at least one required
- `TareaResponseSchema`: full tarea data including `id`, `tenant_id`, `materia_id`, `asignado_a`, `asignado_por`, `estado`, `descripcion`, `contexto_id`, `created_at`, `updated_at`
- `TareaListSchema`: summary fields `id`, `materia_id`, `asignado_a`, `asignado_por`, `estado`, `descripcion` (truncated to 200 chars), `created_at`
- `TareaDetalleSchema`: extends TareaResponseSchema with `comentarios: list[ComentarioTareaSchema]`
- `ComentarioTareaSchema`: fields `id`, `tarea_id`, `autor_id`, `texto`, `created_at`
- `ComentarioCreateSchema`: fields `texto` (str, min 1 char)

#### Scenario: Create schema rejects extra fields
- **WHEN** `TareaCreateSchema` is instantiated with an unknown field
- **THEN** a validation error SHALL be raised

#### Scenario: Update schema requires at least one field
- **WHEN** `TareaUpdateSchema` is instantiated with all None fields
- **THEN** the schema SHALL still be valid (validation of "at least one" can be checked at service level or via `@model_validator`)

### Requirement: Router prefix and permissions

The system SHALL provide a router in `app/api/v1/routers/tareas.py` with prefix `/tareas` and tag `"tareas"`. All endpoints SHALL require JWT authentication. Mutating endpoints SHALL require `require_permission("tareas:gestionar")`.

#### Scenario: Router prefix is /tareas
- **WHEN** the router is created
- **THEN** its prefix SHALL be `/tareas` and tag SHALL be `"tareas"`

### Requirement: GET /tareas — list tareas

`GET /tareas` SHALL return a list of tareas visible to the authenticated user. Query parameters: `estado`, `materia_id`, `asignado_a`, `asignado_por`, `q`. Scope logic:
- PROFESOR/TUTOR → automatically scoped to `asignado_a=<current_user.id>` (propio)
- COORDINADOR/ADMIN → no automatic scope (global), filters apply on top

Response: `list[TareaListSchema]`

#### Scenario: PROFESOR lists tareas
- **WHEN** a PROFESOR calls `GET /tareas`
- **THEN** only tareas where `asignado_a` equals the current user SHALL be returned

#### Scenario: COORDINADOR lists tareas with filters
- **WHEN** a COORDINADOR calls `GET /tareas?estado=Pendiente&materia_id=<id>`
- **THEN** all tareas in the tenant matching the filters SHALL be returned

#### Scenario: No authentication returns 401
- **WHEN** an unauthenticated request is made to `GET /tareas`
- **THEN** a 401 Unauthorized SHALL be returned

### Requirement: GET /tareas/{id} — get tarea detail

`GET /tareas/{id}` SHALL return a single tarea with its comments. Response: `TareaDetalleSchema`

#### Scenario: Get existing tarea
- **WHEN** a valid `id` is provided
- **THEN** the tarea SHALL be returned with its comments

#### Scenario: Get non-existent tarea
- **WHEN** an invalid `id` is provided
- **THEN** a 404 Not Found SHALL be returned

### Requirement: POST /tareas — create tarea

`POST /tareas` SHALL create a new tarea. Requires `tareas:gestionar` permission. Request body: `TareaCreateSchema`. Response: `TareaResponseSchema` with status 201.

#### Scenario: Create tarea successfully
- **WHEN** a valid `TareaCreateSchema` is submitted
- **THEN** a new tarea SHALL be created and returned with status 201

#### Scenario: Create with invalid data returns 422
- **WHEN** invalid data is submitted (e.g., missing `asignado_a`)
- **THEN** a 422 Unprocessable Entity SHALL be returned

#### Scenario: Create without permission returns 403
- **WHEN** a user without `tareas:gestionar` tries to create a tarea
- **THEN** a 403 Forbidden SHALL be returned

### Requirement: PUT /tareas/{id} — update tarea

`PUT /tareas/{id}` SHALL update a tarea's state and/or assigned user. Requires `tareas:gestionar` permission. Request body: `TareaUpdateSchema`. Response: `TareaResponseSchema`.

#### Scenario: Update tarea successfully
- **WHEN** a valid `TareaUpdateSchema` is submitted for an existing tarea
- **THEN** the tarea SHALL be updated and returned

#### Scenario: Update with invalid transition returns 422
- **WHEN** an invalid state transition is submitted
- **THEN** a 422 Unprocessable Entity SHALL be returned with a descriptive message

#### Scenario: Update non-existent tarea returns 404
- **WHEN** an invalid `id` is provided
- **THEN** a 404 Not Found SHALL be returned

### Requirement: DELETE /tareas/{id} — soft-delete tarea

`DELETE /tareas/{id}` SHALL soft-delete a tarea. Requires `tareas:gestionar` permission. Returns 204 No Content.

#### Scenario: Delete existing tarea
- **WHEN** a valid `id` is provided
- **THEN** the tarea SHALL be soft-deleted and 204 returned

#### Scenario: Delete non-existent tarea returns 404
- **WHEN** an invalid `id` is provided
- **THEN** a 404 Not Found SHALL be returned

### Requirement: POST /tareas/{id}/comentarios — add comment

`POST /tareas/{id}/comentarios` SHALL add a comment to a tarea. Requires `tareas:gestionar` permission. Request body: `ComentarioCreateSchema`. Response: `ComentarioTareaSchema` with status 201.

#### Scenario: Add comment successfully
- **WHEN** a valid `ComentarioCreateSchema` is submitted
- **THEN** a comment SHALL be created and returned with status 201

#### Scenario: Add comment to non-existent tarea returns 404
- **WHEN** an invalid `tarea_id` is provided
- **THEN** a 404 Not Found SHALL be returned

### Requirement: GET /tareas/{id}/comentarios — list comments

`GET /tareas/{id}/comentarios` SHALL return all comments for a tarea. Response: `list[ComentarioTareaSchema]`.

#### Scenario: List comments
- **WHEN** a valid `tarea_id` is provided
- **THEN** all non-deleted comments for the tarea SHALL be returned in chronological order

### Requirement: Router registration

The tareas router SHALL be registered in `app/api/v1/routers/__init__.py` as `tareas_router` and included in the main app at prefix `/api/v1`.

#### Scenario: Router is importable
- **WHEN** `from app.api.v1.routers import tareas_router`
- **THEN** the import SHALL succeed

#### Scenario: Router is registered in main app
- **WHEN** the application starts
- **THEN** `GET /api/v1/tareas` SHALL be a valid route
