## Context

activia-trace actualmente implementa autenticación (C-03), RBAC con permisos finos (C-04) y estructura académica (C-06). Sin embargo, **no existe trazabilidad** sobre las acciones que los usuarios ejecutan en el sistema. C-04 estableció el guard `require_permission` pero no registra cuándo ni quién ejecuta una acción protegida.

La auditoría es transversal a todos los módulos futuros: cada importación de calificaciones, envío de comunicación, modificación de equipos docentes o liquidación debe quedar registrada. Además, la **impersonación** (C-07) requiere distinción explícita entre el actor real y la persona impersonada, con auditoría obligatoria de cada inicio/fin de sesión.

Este diseño cubre:
- Modelo `AuditLog` puramente append-only (defensa en profundidad: app + DB).
- Helper `audit()` para registrar acciones estandarizadas desde cualquier servicio.
- Soporte de impersonación con sesión distinguible y trazabilidad completa.
- Endpoints de consulta de audit log y gestión de impersonación.
- Migración 006 con seed de nuevos permisos.

## Goals / Non-Goals

**Goals:**
- Modelo `AuditLog` inmutable: sin UPDATE, sin DELETE (ni lógico ni físico) a nivel app y DB.
- Helper `audit()` que recibe código de acción, detalle JSON, filas afectadas, y opcionalmente materia_id. Captura IP y user-agent automáticamente del request context.
- Registro de toda acción bajo impersonación con `actor_id` (quien impersona) e `impersonado_id` (quien es impersonado).
- Endpoint `POST /api/v1/impersonacion/iniciar` y `POST /api/v1/impersonacion/finalizar` con permiso `impersonacion:usar`.
- Endpoint `GET /api/v1/audit-log` con filtros por acción, fechas, actor_id y paginación. Permiso `auditoria:consultar`.
- `CurrentUser` extendido con `impersonado_id: uuid.UUID | None`.
- Constantes estandarizadas de códigos de acción (`AUDIT_CALIFICACIONES_IMPORTAR`, `AUDIT_PADRON_CARGAR`, etc.).
- Cobertura de tests ≥90% reglas de negocio: append-only, atribución bajo impersonación, registro con código + filas, filtros de consulta.

**Non-Goals:**
- **No implementar** la integración de auditoría en módulos específicos (eso se hace en cada change: C-07 usuarios, C-09 calificaciones, C-10 comunicaciones, etc.). Este change provee la infraestructura; cada change futuro inyecta `audit()` donde corresponda.
- **No caché** de audit log — las consultas van directo a DB con índices adecuados.
- **No límite de retención** por ahora — el audit log es append-only sin purge.
- **No dashboard/UI** de auditoría — solo API. El frontend es responsabilidad de C-21 en adelante.

## Decisions

### D-01: Modelo AuditLog SIN TimeStampedMixin

**Decisión:** `AuditLog` hereda de `Base` pero NO de `TimeStampedMixin`. Tiene su propio `id` (UUID PK) y `fecha_hora` (TIMESTAMPTZ con server default `now()`). No tiene `created_at`, `updated_at`, `deleted_at`.

**Alternativa considerada:** Usar `TimeStampedMixin` con `deleted_at` nullable que nunca se use.

**Razón:** `TimeStampedMixin` provee soft delete (`deleted_at`), que está en conflicto directo con append-only. Si el mixin tiene `deleted_at`, un desarrollador futuro podría hacer `soft_delete()` sobre un audit log. No tener el campo es defensa en profundidad — es imposible soft-delete lo que no existe. Además, `fecha_hora` es semánticamente el momento del evento, no el momento de creación del registro (que debería ser idéntico, pero conceptualmente es el "cuándo ocurrió la acción").

`TenantScopedMixin` tampoco se usa directamente (el modelo define su propia FK a tenant para claridad).

### D-02: Append-only enforcement en dos capas (app + DB)

**Decisión:** 
- **Capa app (repositorio)**: `AuditLogRepository` expone solo `create()` y `get_many()` / `get()`. No tiene `update()`, `soft_delete()`, ni `hard_delete()`. No hereda de `BaseRepository` (que tiene soft delete). 
- **Capa DB (PostgreSQL)**: Trigger `BEFORE UPDATE` y `BEFORE DELETE` en la tabla `audit_log` que lanza una excepción (`RAISE EXCEPTION`).

**Alternativa considerada:** Solo capa app confiando en que ningún repository haga delete.

**Razón:** Defensa en profundidad. Un error en el repositorio (ej: llamar `session.execute(delete(...))` por accidente) o un query directo a la base de datos no debería poder eliminar registros. El trigger a nivel DB es el último cortafuegos.

### D-03: Helper `audit()` como función de servicio, no decorator FastAPI

**Decisión:** `audit()` es una función asíncrona en `app/services/audit_service.py` que recibe parámetros explícitos (`action_code`, `db`, `current_user`, `detalle`, `filas_afectadas`, `materia_id`, `ip`, `user_agent`). Se llama desde servicios de negocio (no desde routers).

**Alternativa considerada:** Decorator FastAPI `@audit("CODIGO")` que intercepta request/response.

**Razón:** Los decorators de endpoint tienen problemas:
1. No tienen acceso fácil al detalle JSON que se genera durante la ejecución del servicio.
2. No pueden capturar `filas_afectadas` que se determina tras la operación.
3. Acoplan la auditoría al router, cuando la lógica de negocio vive en servicios.
4. Dificultan el testeo unitario del registro de auditoría.

La función directa permite que el servicio decida qué y cuándo auditar, con control fino sobre el detalle.

### D-04: Impersonación via `contextvars` + CurrentUser extendido

**Decisión:** La impersonación se maneja con un `contextvars` (`_impersonated_user`) que se setea en el endpoint `POST /impersonacion/iniciar` y se limpia en `POST /impersonacion/finalizar`. El middleware/dependency `get_current_user` verifica este context var y, si está presente, setea `impersonado_id` en el `CurrentUser`. El `actor_id` siempre es el usuario autenticado original.

**Alternativa considerada:** Estado de impersonación en Redis o DB con TTL.

**Razón:** La sesión de impersonación dura lo que dura el request (stateless). No necesita almacenamiento persistente porque cada request de impersonación requiere el token JWT del usuario original. El `contextvars` asegura que no haya fuga entre requests (es aislado por el event loop de FastAPI/Starlette). Es simple, rápido y no requiere infraestructura adicional.

**Flujo:**
1. `POST /impersonacion/iniciar` → valida `impersonacion:usar`, verifica que el usuario objetivo existe y pertenece al mismo tenant, setea `_impersonated_user`, registra `IMPERSONACION_INICIAR` en audit log.
2. Request subsiguiente → `get_current_user` detecta `_impersonated_user` → setea `impersonado_id` en `CurrentUser`.
3. Acción durante impersonación → el servicio llama `audit()` con `actor_id=current_user.id` y `impersonado_id=current_user.impersonado_id`.
4. `POST /impersonacion/finalizar` → limpia `_impersonated_user`, registra `IMPERSONACION_FINALIZAR`.

### D-05: Captura de IP y User-Agent desde el request

**Decisión:** La IP y user-agent se extraen en el service `audit_service.py` a partir del request object de Starlette. Si no hay request disponible (ej: background job), se usa `"SYSTEM"` para ip y `None` para user_agent. Se implementa una función helper `_extract_request_meta(request: Request | None) -> tuple[str, str | None]`.

**Alternativa considerada:** Capturar en el router y pasar al servicio.

**Razón:** La mayoría de los calls a `audit()` vienen de servicios que no tienen acceso al request. Preferimos pasar el request como opcional; si el caller no lo provee, se registra como acción de sistema. Esto mantiene los servicios limpios.

### D-06: Índices en audit_log para consultas de auditoría

**Decisión:** Se crean índices para los filtros más comunes:
- `(tenant_id, fecha_hora DESC)` — consulta cronológica dentro de un tenant.
- `(tenant_id, accion)` — filtrar por tipo de acción.
- `(tenant_id, actor_id)` — filtrar por actor.

**Razón:** El audit log puede crecer mucho. Sin índices, las consultas de auditoría serán O(n) sobre toda la tabla. Estos cubren el 90% de los filtros esperados.

### D-07: Seed de permisos `impersonacion:usar` y `auditoria:consultar`

**Decisión:** Se agregan en la migración 006 los permisos:
- `impersonacion:usar` → asignado a ADMIN.
- `auditoria:consultar` → asignado a ADMIN y COORDINADOR.

**Razón:** Según la matriz de `03_actores_y_roles.md`, ADMIN tiene acceso total. COORDINADOR puede consultar auditoría (necesita trazabilidad de su equipo). La impersonación es exclusiva de ADMIN por ahora — es una capacidad sensible que permite actuar como otro usuario.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Performance**: audit log puede crecer mucho (millones de registros), impactando queries de consulta. | Índices cubren los filtros principales (D-06). El endpoint de consulta tiene paginación obligatoria (limit+offset) y máximo de 1000 registros por página. |
| **Crecimiento de almacenamiento**: sin límite de retención, la tabla puede ocupar espacio significativo. | Non-goal: el purge no está en scope. Se documenta como mejora futura. PostgreSQL TOAST comprime JSONB, y los índices son pequeños comparados con los datos. |
| **Impersonación no persiste entre requests**: si el usuario no llama a `finalizar` antes de que expire su token, la sesión de impersonación termina. | Es intencional: la impersonación está atada al token JWT. Si el token expira, el usuario debe volver a autenticarse y la impersonación se pierde (se registra `IMPERSONACION_FINALIZAR` implícita). |
| **Concurrencia en audit_service**: múltiples llamadas a `audit()` en el mismo request. | No hay problema — cada llamada crea un registro independiente. El flush es seguro en sesiones async. |
| **Trigger DB añade overhead en writes**. | El trigger es mínimo (`BEFORE UPDATE/DELETE` con `RAISE EXCEPTION`). No hay lógica pesada. |


The design has been written. Now let me get the instructions for `specs` since it's also unblocked by proposal.
