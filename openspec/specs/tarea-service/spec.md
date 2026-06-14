## ADDED Requirements

### Requirement: TareaService initialization

The system SHALL provide a `TareaService` in `app/services/tarea_service.py` that receives `db: AsyncSession`, `tenant_id: UUID`, and `usuario_actual: UUID` in its constructor. It SHALL initialize `TareaRepository` and `ComentarioTareaRepository` internally.

#### Scenario: Service initialization
- **WHEN** a `TareaService` is instantiated with valid parameters
- **THEN** it SHALL create internal repository instances scoped to the provided `tenant_id`

### Requirement: Crear tarea

`TareaService.crear(datos: TareaCreateSchema) -> Tarea` SHALL:
- Create a new `Tarea` with the provided data, setting `asignado_por` to the current user
- Log an `AUDIT_TAREA_CREAR` audit event
- Return the created `Tarea`

#### Scenario: Create tarea successfully
- **WHEN** `crear()` is called with valid `TareaCreateSchema` data
- **THEN** a new `Tarea` SHALL be created with `asignado_por` set to the current user, and an audit event SHALL be recorded

### Requirement: Actualizar tarea (estado y/o delegación)

`TareaService.actualizar(tarea_id: UUID, datos: TareaUpdateSchema) -> Tarea | None` SHALL:
- Load the existing `Tarea`
- If `asignado_a` changed → validate new user exists, update field, log `AUDIT_TAREA_DELEGAR`
- If `estado` changed → validate transition per D3 rules, log `AUDIT_TAREA_ACTUALIZAR_ESTADO`
- If `estado` and `asignado_a` both changed → apply both and log both audit events
- Return updated `Tarea` or `None` if not found

#### Scenario: Update estado successfully
- **WHEN** `actualizar()` is called with a valid state transition (e.g., Pendiente → En progreso)
- **THEN** the tarea's state SHALL be updated and an audit event SHALL be recorded

#### Scenario: Invalid state transition raises ValueError
- **WHEN** `actualizar()` is called with an invalid state transition (e.g., Pendiente → Resuelta)
- **THEN** a `ValueError` SHALL be raised with a descriptive message

#### Scenario: Delegar tarea
- **WHEN** `actualizar()` is called with a new `asignado_a` UUID
- **THEN** the tarea's `asignado_a` SHALL be updated and an `AUDIT_TAREA_DELEGAR` audit event SHALL be recorded

#### Scenario: Tarea not found returns None
- **WHEN** `actualizar()` is called with a non-existent `tarea_id`
- **THEN** `None` SHALL be returned

### Requirement: Eliminar tarea (soft-delete)

`TareaService.eliminar(tarea_id: UUID) -> bool` SHALL soft-delete a tarea and return `True`, or `False` if not found.

#### Scenario: Delete existing tarea
- **WHEN** `eliminar()` is called with a valid `tarea_id`
- **THEN** the tarea SHALL be soft-deleted and `True` returned

#### Scenario: Delete non-existent tarea
- **WHEN** `eliminar()` is called with an invalid `tarea_id`
- **THEN** `False` SHALL be returned

### Requirement: Obtener tarea con comentarios

`TareaService.obtener(tarea_id: UUID) -> dict | None` SHALL return the tarea details along with its comments, or `None` if not found.

#### Scenario: Get tarea with comments
- **WHEN** `obtener()` is called with a valid `tarea_id`
- **THEN** a dict SHALL be returned with tarea fields and a `comentarios` list

#### Scenario: Tarea not found returns None
- **WHEN** `obtener()` is called with an invalid `tarea_id`
- **THEN** `None` SHALL be returned

### Requirement: Listar tareas

`TareaService.listar(asignado_a: UUID | None = None, estado: EstadoTarea | None = None, materia_id: UUID | None = None, asignado_por: UUID | None = None, q: str | None = None) -> list[dict]` SHALL return tareas matching the provided filters, delegated to `TareaRepository.listar()`.

#### Scenario: List all tareas
- **WHEN** `listar()` is called without filters
- **THEN** all non-deleted tareas in the tenant SHALL be returned

#### Scenario: List filtered by estado
- **WHEN** `listar(estado=EstadoTarea.PENDIENTE)` is called
- **THEN** only tareas with `estado = "Pendiente"` SHALL be returned

### Requirement: Agregar comentario a tarea

`TareaService.agregar_comentario(tarea_id: UUID, texto: str) -> ComentarioTarea` SHALL:
- Validate the tarea exists and is not deleted
- Create a new `ComentarioTarea` with `autor_id` set to the current user
- Log an `AUDIT_TAREA_COMENTAR` audit event
- Return the created `ComentarioTarea`

#### Scenario: Add comment to existing tarea
- **WHEN** `agregar_comentario()` is called with a valid `tarea_id` and `texto`
- **THEN** a `ComentarioTarea` SHALL be created and an audit event SHALL be recorded

#### Scenario: Add comment to deleted tarea raises ValueError
- **WHEN** `agregar_comentario()` is called with a soft-deleted `tarea_id`
- **THEN** a `ValueError` SHALL be raised
