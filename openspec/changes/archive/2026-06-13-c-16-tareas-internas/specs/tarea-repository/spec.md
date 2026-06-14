## ADDED Requirements

### Requirement: TareaRepository inherits BaseRepository

The system SHALL provide a `TareaRepository` in `app/repositories/tarea_repository.py` extending `BaseRepository[Tarea]` with tenant-scoped CRUD.

#### Scenario: Repository initialization
- **WHEN** a `TareaRepository` is created with an `AsyncSession` and a `tenant_id`
- **THEN** it SHALL inherit base CRUD methods: `create`, `get`, `get_many`, `update`, `soft_delete`

### Requirement: List tareas with filters

`TareaRepository` SHALL provide a `listar` method that accepts optional filters:

- `asignado_a`: UUID — filter by assigned user
- `asignado_por`: UUID — filter by assigning user
- `materia_id`: UUID — filter by materia
- `estado`: `EstadoTarea` — filter by state
- `q`: str — full-text search on `descripcion` using ILIKE

All filters SHALL be tenant-scoped and exclude soft-deleted records (unless `include_deleted=True`).

#### Scenario: List with asignado_a filter
- **WHEN** `listar(asignado_a=<usuario_id>)` is called
- **THEN** only tareas where `asignado_a` matches the given UUID SHALL be returned

#### Scenario: List with multiple filters
- **WHEN** `listar(estado=<estado>, materia_id=<materia_id>)` is called
- **THEN** only tareas matching ALL provided filters SHALL be returned

#### Scenario: List with free text search
- **WHEN** `listar(q="algo")` is called
- **THEN** tareas whose `descripcion` contains "algo" (case-insensitive) SHALL be returned

#### Scenario: List without filters
- **WHEN** `listar()` is called with no optional filters
- **THEN** all non-deleted tareas in the tenant scope SHALL be returned

### Requirement: ComentarioTareaRepository

The system SHALL provide a `ComentarioTareaRepository` in `app/repositories/tarea_repository.py` with:

- `create(comentario: ComentarioTarea) -> ComentarioTarea`
- `listar_por_tarea(tarea_id: UUID) -> list[ComentarioTarea]` — ordered by `created_at` ASC, tenant-scoped

#### Scenario: Create comentario
- **WHEN** `create()` is called with a `ComentarioTarea` instance
- **THEN** the record SHALL be persisted

#### Scenario: List comentarios by tarea
- **WHEN** `listar_por_tarea(tarea_id)` is called
- **THEN** all non-deleted comentarios for that tarea SHALL be returned in chronological order
