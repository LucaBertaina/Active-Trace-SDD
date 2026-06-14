## Why

El sistema necesita un **módulo de tareas internas** para que los equipos docentes y coordinación puedan gestionar trabajo administrativo con trazabilidad completa: asignación, seguimiento, comentarios y cierre. A diferencia de los avisos (comunicación one-to-many del tablón) y las comunicaciones (emails transaccionales con cola de aprobación), las tareas son **workflow asincrónico entre roles** con estado visible, asignador/asignado y posibilidad de delegación.

Las entidades `Tarea` y `ComentarioTarea` ya están modeladas en la KB (E12), el permiso `tareas:gestionar` ya está seedeado desde la migración 003 y los roles PROFESOR, TUTOR, COORDINADOR y ADMIN ya tienen este permiso asignado. Lo que falta es la implementación completa: modelos ORM, repository, service, manejo de transiciones de estado, comentarios en hilo, API REST y migración.

## What Changes

- Crear modelo ORM `Tarea` con `TenantScopedMixin`, `TimeStampedMixin`, soft-delete y UUID PK
- Crear modelo ORM `ComentarioTarea` con `TenantScopedMixin`, `TimeStampedMixin`, soft-delete y UUID PK
- Agregar enum `EstadoTarea` (Pendiente, En progreso, Resuelta, Cancelada) en `app/models/enums.py`
- Crear repository `TareaRepository` con CRUD tenant-scoped, filtros por estado/materia/asignado/asignador, y query de comentarios por tarea
- Crear service `TareaService` con lógica de creación, transiciones de estado con reglas de negocio, delegación y comentarios
- Endpoints REST:
  - `GET /tareas` — listar tareas visibles según el rol (propias para PROFESOR/TUTOR, globales para COORDINADOR/ADMIN) con filtros
  - `GET /tareas/{id}` — detalle de tarea con comentarios
  - `POST /tareas` — crear tarea (`tareas:gestionar`)
  - `PUT /tareas/{id}` — actualizar tarea (cambiar estado, reasignar)
  - `DELETE /tareas/{id}` — soft-delete (`tareas:gestionar`)
  - `POST /tareas/{id}/comentarios` — agregar comentario
  - `GET /tareas/{id}/comentarios` — listar comentarios de una tarea
- Agregar constantes de auditoría `AUDIT_TAREA_CREAR`, `AUDIT_TAREA_ACTUALIZAR_ESTADO`, `AUDIT_TAREA_COMENTAR`, `AUDIT_TAREA_DELEGAR`
- Crear migración Alembic 013 (revises: `a3b4c5d6e7f8`) con tablas `tarea` y `comentario_tarea`
- **BREAKING**: Ninguno — módulo completamente nuevo, sin cambios a tablas existentes

## Capabilities

### New Capabilities

- `tarea-model`: Modelos ORM `Tarea` y `ComentarioTarea`, enum `EstadoTarea`, constantes de auditoría, migración Alembic 013
- `tarea-repository`: Repositorio `TareaRepository` con CRUD tenant-scoped, filtros por estado/materia/asignado/asignador, consulta de comentarios
- `tarea-service`: Servicio `TareaService` con lógica de creación, transiciones de estado, delegación con trazabilidad y comentarios en hilo
- `tarea-api`: Endpoints REST para CRUD de tareas, cambio de estado, delegación, listado con filtros y comentarios

### Modified Capabilities

- _(ninguna — no se modifican specs existentes)_

## Impact

- **Backend**: Nuevos archivos en `app/models/`, `app/repositories/`, `app/services/`, `app/schemas/`, `app/api/v1/routers/`
- **Enums**: Se agrega `EstadoTarea` a `app/models/enums.py`
- **Audit**: Se agregan constantes `AUDIT_TAREA_CREAR`, `AUDIT_TAREA_ACTUALIZAR_ESTADO`, `AUDIT_TAREA_COMENTAR`, `AUDIT_TAREA_DELEGAR` a `app/services/audit_service.py`
- **DB**: Migración 013 crea tablas `tarea` y `comentario_tarea`
- **Frontend**: Fuera de scope en este change (se implementa en change futuro de frontend)
