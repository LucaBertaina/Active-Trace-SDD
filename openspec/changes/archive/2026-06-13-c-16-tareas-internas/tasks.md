## 1. Enums and Audit Constants

- [x] 1.1 Add `EstadoTarea` enum (Pendiente, En progreso, Resuelta, Cancelada) to `app/models/enums.py`
- [x] 1.2 Add `AUDIT_TAREA_CREAR`, `AUDIT_TAREA_ACTUALIZAR_ESTADO`, `AUDIT_TAREA_COMENTAR`, `AUDIT_TAREA_DELEGAR` constants to `app/services/audit_service.py`
- [x] 1.3 Add `EstadoTarea` to `__all__` in `app/models/enums.py`

## 2. Pydantic Schemas

- [x] 2.1 Create `app/schemas/tarea.py` with `TareaCreateSchema` (materia_id nullable, asignado_a, descripcion, contexto_id nullable — `extra='forbid'`)
- [x] 2.2 Add `TareaUpdateSchema` (asignado_a optional, estado optional — `extra='forbid'`)
- [x] 2.3 Add `TareaResponseSchema` (full response with all tarea fields)
- [x] 2.4 Add `TareaListSchema` (summary fields for list endpoint)
- [x] 2.5 Add `TareaDetalleSchema` (extends TareaResponseSchema with comentarios list)
- [x] 2.6 Add `ComentarioTareaSchema` (id, tarea_id, autor_id, texto, created_at)
- [x] 2.7 Add `ComentarioCreateSchema` (texto: str, min 1 char)

## 3. ORM Models

- [x] 3.1 Create `app/models/tarea.py` with `Tarea` model inheriting `TimeStampedMixin` and `TenantScopedMixin`
- [x] 3.2 Add `__tablename__`, all mapped columns (materia_id nullable, asignado_a, asignado_por, estado with server_default Pendiente, descripcion, contexto_id nullable), FKs and indexes to `Tarea`
- [x] 3.3 Create `ComentarioTarea` model inheriting `TimeStampedMixin` and `TenantScopedMixin` with tarea_id, autor_id, texto
- [x] 3.4 Add both models to `app/models/__init__.py`

## 4. Alembic Migration

- [x] 4.1 Generate migration `013_add_tarea_and_comentario_tarea` (`alembic revision --autogenerate`) or write manually with revises `a3b4c5d6e7f8`
- [x] 4.2 Add `sa.Enum` type `estado_tarea` to migration
- [x] 4.3 Create `tarea` table with all columns, FKs (tenant, materia, user x2), server default for estado
- [x] 4.4 Create `comentario_tarea` table with all columns and FKs (tenant, tarea, user)
- [x] 4.5 Add indexes: `ix_tarea_tenant_estado`, `ix_tarea_tenant_asignado_a`, `ix_tarea_tenant_materia`, `ix_comentario_tarea_tarea`
- [x] 4.6 Implement `downgrade()` to drop both tables and enum type

## 5. Repository

- [x] 5.1 Create `app/repositories/tarea_repository.py` with `TareaRepository` extending `BaseRepository[Tarea]` and `_model` property
- [x] 5.2 Implement base CRUD methods (create, get, list, update, soft-delete) via inheritance
- [x] 5.3 Implement `listar()` with optional filters: `asignado_a`, `asignado_por`, `materia_id`, `estado`, `q` (ILIKE on descripcion), with dynamic WHERE construction
- [x] 5.4 Create `ComentarioTareaRepository` in same file with `create()` and `listar_por_tarea(tarea_id)` — ordered by created_at ASC, tenant-scoped

## 6. Service

- [x] 6.1 Create `app/services/tarea_service.py` with `__init__(self, db, tenant_id, usuario_actual)` and repository initialization
- [x] 6.2 Implement `crear(datos: TareaCreateSchema) -> Tarea` — create tarea with audit `AUDIT_TAREA_CREAR`
- [x] 6.3 Implement `actualizar(id, datos: TareaUpdateSchema) -> Tarea | None` — handle state transitions (validate per D3 rules), delegation tracking, audit events for each change
- [x] 6.4 Implement `validar_transicion(estado_actual, estado_nuevo) -> bool` — validate state transitions per D3 rules, raise ValueError for invalid transitions
- [x] 6.5 Implement `eliminar(id) -> bool` — soft delete with audit
- [x] 6.6 Implement `obtener(id) -> dict | None` — single tarea with comments list
- [x] 6.7 Implement `listar(asignado_a, estado, materia_id, asignado_por, q) -> list[dict]` — delegates to repository
- [x] 6.8 Implement `agregar_comentario(tarea_id, texto) -> ComentarioTarea` — validates tarea exists and not deleted, creates comment, audit `AUDIT_TAREA_COMENTAR`

## 7. Router and API

- [x] 7.1 Create `app/api/v1/routers/tareas.py` with `router = APIRouter(prefix='/tareas', tags=['tareas'])` and `_get_service` dependency factory
- [x] 7.2 Implement `GET /tareas` — list with scope logic (propio/global based on roles), query parameter filters
- [x] 7.3 Implement `GET /tareas/{id}` — get single tarea with comments (`TareaDetalleSchema`)
- [x] 7.4 Implement `POST /tareas` — create tarea (`require_permission('tareas:gestionar')`, 201)
- [x] 7.5 Implement `PUT /tareas/{id}` — update estado and/or delegar (`require_permission('tareas:gestionar')`, validate transitions, return 422 for invalid)
- [x] 7.6 Implement `DELETE /tareas/{id}` — soft-delete (`require_permission('tareas:gestionar')`, 204)
- [x] 7.7 Implement `POST /tareas/{id}/comentarios` — add comment (`require_permission('tareas:gestionar')`, 201)
- [x] 7.8 Implement `GET /tareas/{id}/comentarios` — list comments (`require_permission('tareas:gestionar')`)

## 8. Wire Router

- [x] 8.1 Import `tareas_router` in `app/api/v1/routers/__init__.py` and add to `__all__`
- [x] 8.2 Add `tareas_router` to router registrations in `app/main.py` with prefix `/api/v1`

## 9. Tests

- [x] 9.1 Write unit tests for `EstadoTarea` enum values and string representations
- [x] 9.2 Write unit tests for Pydantic schemas validation (`test_tarea_schemas.py`)
- [x] 9.3 Write integration tests for `Tarea` and `ComentarioTarea` ORM models (create, soft-delete, FKs)
- [x] 9.4 Write repository tests: base CRUD, `listar` with all filter combinations (asignado_a, estado, materia_id, q)
- [x] 9.5 Write repository tests: `listar` with free text search (ILIKE), scope filtering
- [x] 9.6 Write repository tests: `ComentarioTareaRepository.create` and `listar_por_tarea`
- [x] 9.7 Write service tests: `crear` with valid data, audit logging
- [x] 9.8 Write service tests: `actualizar` — valid/invalid state transitions, delegation tracking, dual change (state + asignado_a)
- [x] 9.9 Write service tests: `agregar_comentario` — success, fails for deleted tarea, audit logging
- [x] 9.10 Write API integration tests: full CRUD endpoints, scope filtering (propio vs global), permission enforcement (403s), 404s, 422s on invalid transitions
- [x] 9.11 Verify coverage meets thresholds: ≥80% lines, ≥90% reglas de negocio
