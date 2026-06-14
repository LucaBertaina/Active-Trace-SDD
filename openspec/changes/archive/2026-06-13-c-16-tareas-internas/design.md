## Context

activia-trace necesita un **módulo de tareas internas** para workflow asincrónico entre roles del equipo docente y coordinación. A diferencia del módulo de avisos (tablón one-to-many) y comunicaciones (emails transaccionales), las tareas tienen estado mutable, asignador/asignado explícitos, posibilidad de delegación e hilo de comentarios.

El permiso `tareas:gestionar` ya está seedeado (migración 003) con los siguientes alcances:
- **PROFESOR**: scope `propio` — ve solo tareas donde es `asignado_a`
- **TUTOR**: scope `propio` — mismo comportamiento
- **COORDINADOR**: scope `global` — ve todas las tareas del tenant
- **ADMIN**: scope `global` — ve todas las tareas del tenant

Los modelos de datos están especificados en KB §E12 (Tarea, ComentarioTarea). Este change implementa desde los modelos ORM hasta la API REST.

**Estado actual**: Migración más reciente es `a3b4c5d6e7f8_012_add_aviso_and_acknowledgment_aviso.py`. La migración 013 será la de este change.

**PA-08 resuelta**: El ciclo de vida de una tarea y sus transiciones de estado se definen explícitamente en la sección de decisiones (D3).

## Goals / Non-Goals

**Goals:**

- Modelos ORM para `Tarea` y `ComentarioTarea` con multi-tenancy row-level, soft-delete, UUID PK
- Enum `EstadoTarea` (Pendiente, En progreso, Resuelta, Cancelada) con transiciones validadas
- Repositorio `TareaRepository` con CRUD tenant-scoped + filtros por estado/materia/asignado/asignador/búsqueda libre
- Servicio `TareaService` con:
  - Creación de tareas con validación de campos requeridos
  - Transiciones de estado con reglas de negocio
  - Delegación con trazabilidad (registra quién reasigna y a quién)
  - Comentarios en hilo (append-only)
- Endpoints REST:
  - `GET /tareas` — listar con filtros (scope propio/global según rol)
  - `GET /tareas/{id}` — detalle con comentarios
  - `POST /tareas` — crear tarea (`tareas:gestionar`)
  - `PUT /tareas/{id}` — actualizar estado y/o reasignar (`tareas:gestionar`)
  - `DELETE /tareas/{id}` — soft-delete (`tareas:gestionar`)
  - `POST /tareas/{id}/comentarios` — agregar comentario
  - `GET /tareas/{id}/comentarios` — listar comentarios
- Constantes de auditoría `AUDIT_TAREA_CREAR`, `AUDIT_TAREA_ACTUALIZAR_ESTADO`, `AUDIT_TAREA_COMENTAR`, `AUDIT_TAREA_DELEGAR`
- Migración Alembic 013 con tablas `tarea` y `comentario_tarea`
- Schemas Pydantic v2 con `extra='forbid'` para request/response
- Cobertura de tests ≥80% líneas, ≥90% reglas de negocio

**Non-Goals:**

- Interfaz frontend (se implementa en change futuro de frontend)
- Notificaciones push ni emails al asignar/modificar tarea
- Archivos adjuntos en tareas o comentarios
- Edición o eliminación de comentarios (append-only)
- Tareas recurrentes o plantillas de tareas
- Vencimiento automático de tareas (sin timer/expiraciones)
- Flujo de aprobación multi-paso (solo asignador ↔ asignado)

## Decisions

### D1. `ComentarioTarea` incluye `TenantScopedMixin` (propio `tenant_id`)

**Context**: `ComentarioTarea` tiene `tarea_id` FK → `Tarea`, y `Tarea` ya tiene `tenant_id`. Podría derivarse como en `AcknowledgmentAviso`.

**Decisión**: `ComentarioTarea` SÍ incluye `TenantScopedMixin` con su propio `tenant_id`. A diferencia de `AcknowledgmentAviso` (que siempre se accede vía `Aviso`), los comentarios pueden consultarse directamente desde el repository con filtros tenant-scoped sin necesidad de join. Además, la KB explícitamente lista `tenant_id` como atributo de `ComentarioTarea`.

**Alternativa considerada**: Derivar tenant del padre vía join. Se descarta porque la consulta directa de comentarios filtrados por tenant es más simple y evita joins innecesarios. La redundancia es mínima (un UUID extra) y el riesgo de inconsistencia es bajo porque el tenant siempre se asigna desde la sesión al crear.

### D2. `contexto_id` como UUID genérico sin FK declarativa

**Context**: La KB define `contexto_id` como "referencia opcional a otra entidad del dominio". No hay una entidad específica a la que apunte.

**Decisión**: `contexto_id` se almacena como `UUID` nullable sin constraint de FK en la base de datos. La semántica es puramente de negocio: apunta al ID de cualquier entidad relevante (ej: una comunicación, un aviso, una materia). El service valida que el UUID sea válido si se provee, sin verificar existencia en otra tabla. Esto permite máxima flexibilidad sin acoplar el modelo de tareas a entidades específicas.

**Alternativa considerada**: FK polimórfica con `contexto_tipo` + `contexto_id`. Se descarta por over-engineering — no hay requerimiento de integridad referencial para este campo, y el costo de la complejidad extra no se justifica.

### D3. Transiciones de estado con reglas explícitas

**Context**: PA-08 pregunta cuáles son los estados y transiciones posibles de una tarea.

**Decisión**: Se define la siguiente máquina de estados:

```
Pendiente ──→ En progreso  (asignado comienza a trabajar)
Pendiente ──→ Cancelada    (se cancela antes de comenzar)
En progreso ──→ Resuelta    (asignado marca como completada)
En progreso ──→ Cancelada   (se cancela en medio del trabajo)
Resuelta ──→ Pendiente     (coordinador reabre con observación)
Cancelada ──→ Pendiente    (se reactiva una tarea cancelada)
```

**Reglas de validación** (en `TareaService`):
- `Pendiente → Cancelada`: cualquier usuario con permiso
- `Pendiente → En progreso`: solo el asignado puede aceptar
- `En progreso → Resuelta`: solo el asignado puede marcar como completada
- `En progreso → Cancelada`: cualquier usuario con permiso
- `Resuelta → Pendiente`: solo COORDINADOR/ADMIN puede reabrir
- `Cancelada → Pendiente`: solo COORDINADOR/ADMIN puede reactivar

**Transiciones inválidas**: lanzan `ValueError` con mensaje descriptivo.
No hay transiciones implícitas — cada cambio de estado requiere una llamada explícita a `PUT /tareas/{id}`.

### D4. Servicio único de transición que maneja estado + delegación + auditoría en un solo método

**Context**: El `PUT /tareas/{id}` permite cambiar estado y/o reasignar. Ambas operaciones pueden ocurrir simultáneamente.

**Decisión**: El método `actualizar()` en `TareaService` recibe un schema `TareaUpdateSchema` que puede contener `estado` y/o `asignado_a`. El método:
1. Carga la tarea actual
2. Si `asignado_a` cambió → registra `AUDIT_TAREA_DELEGAR` + actualiza el campo
3. Si `estado` cambió → valida la transición (D3) + registra `AUDIT_TAREA_ACTUALIZAR_ESTADO`
4. Si ambos cambian → se registran ambos eventos de auditoría
5. Persiste y retorna la tarea actualizada

Esto permite atomicidad en la operación y evita llamadas separadas para delegar y cambiar estado.

### D5. Filtrado de listado por scope (propio/global) en repository, no en service

**Context**: PROFESOR/TUTOR solo ven tareas donde son `asignado_a`. COORDINADOR/ADMIN ven todas.

**Decisión**: El método `listar()` de `TareaRepository` acepta un parámetro opcional `asignado_a: UUID | None`. Si se provee, filtra por ese usuario. El service decide si pasar el ID del usuario actual según el scope del rol. Esto mantiene la lógica de visibilidad en una sola query SQL eficiente, sin filtrar en memoria.

```
GET /tareas → service detecta scope del usuario
  scope=propio  → repo.listar(tenant_id, asignado_a=usuario.id)
  scope=global  → repo.listar(tenant_id, asignado_a=None)
```

**Alternativa considerada**: Dos queries separadas. Se descarta porque es equivalente y añade complejidad innecesaria.

### D6. Filtros dinámicos con Query Parameters en el router

**Context**: F8.3 requiere filtros por docente asignado, asignador, materia, estado y búsqueda libre.

**Decisión**: El endpoint `GET /tareas` acepta query parameters opcionales: `estado`, `materia_id`, `asignado_a`, `asignado_por`, `q` (búsqueda libre en `descripcion`). El repository construye dinámicamente los filtros `WHERE` solo si el parámetro está presente. La búsqueda libre usa `ILIKE` sobre `descripcion`.

**Alternativa considerada**: Filtros post-query en Python. Se descarta por ineficiente — la tabla de tareas puede tener cientos de registros activos.

### D7. Comentarios como sub-recurso de tarea

**Context**: Los comentarios se leen y escriben siempre en contexto de una tarea específica.

**Decisión**: Los endpoints de comentarios cuelgan de `/tareas/{id}/comentarios`. El repository de comentarios (`ComentarioTareaRepository`) es simple: create + list por tarea_id, ambos tenant-scoped. No hay update ni delete (append-only). El service valida que la tarea exista y no esté soft-deleteada antes de permitir comentar.

## Risks / Trade-offs

- **[R1] Performance de query de listado**: La query combina múltiples filtros opcionales con ILIKE.
  **Mitigación**: Índices compuestos en `(tenant_id, deleted_at, asignado_a)`, `(tenant_id, deleted_at, materia_id)`, y `(tenant_id, deleted_at, estado)`.

- **[R2] Crecimiento de `ComentarioTarea`**: En tareas de alta actividad, los comentarios pueden acumularse.
  **Mitigación**: Cada comentario es un registro liviano (UUIDx4 + texto + timestamps). PostgreSQL maneja millones sin problema. El frontend paginará los comentarios si es necesario.

- **[R3] `contexto_id` sin FK**: No hay integridad referencial a nivel DB.
  **Mitigación**: Es intencional — el campo es una referencia semántica a cualquier entidad del dominio. No hay requerimiento de integridad referencial.

- **[R4] Scope de visibilidad en repository**: Si un COORDINADOR pierde el rol, el scope cambia automáticamente.
  **Mitigación**: El scope se determina desde el JWT del usuario en cada request. No hay caché de permisos. Es correcto por diseño.

## Migration Plan

1. Crear migración Alembic 013 `013_add_tarea_and_comentario_tarea.py` (revises: `a3b4c5d6e7f8`)
2. La migración crea:
   - Enum type `estado_tarea` con valores `Pendiente`, `En progreso`, `Resuelta`, `Cancelada`
   - Tabla `tarea` con columnas: id, tenant_id, materia_id (nullable), asignado_a, asignado_por, estado, descripcion, contexto_id (nullable), created_at, updated_at, deleted_at
   - FKs: tenant_id → tenant, materia_id → materia, asignado_a → user, asignado_por → user
   - Índices: `ix_tarea_tenant_estado`, `ix_tarea_tenant_asignado_a`, `ix_tarea_tenant_materia`
   - Tabla `comentario_tarea` con columnas: id, tenant_id, tarea_id, autor_id, texto, created_at, updated_at, deleted_at
   - FKs: tenant_id → tenant, tarea_id → tarea, autor_id → user
   - Índice: `ix_comentario_tarea_tarea`
3. Rollback: `alembic downgrade -1` elimina ambas tablas y el enum type.

## Open Questions

- ~~**PA-08**: ¿Cuáles son los estados y transiciones de una tarea?~~ Resuelto en D3.
