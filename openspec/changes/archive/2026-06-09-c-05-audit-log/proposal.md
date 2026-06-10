## Why

activia-trace es una plataforma multi-tenant que gestiona datos académicos sensibles, comunicación saliente, liquidaciones y equipos docentes. Hoy existe RBAC (C-04) y autenticación (C-03), pero **ninguna acción queda registrada**: no hay trazabilidad de quién hizo qué, cuándo, bajo qué contexto ni cuántos registros afectó. Sin un audit log append-only, es imposible cumplir con requerimientos de auditoría interna, detectar uso indebido de la impersonación (C-07), ni reconstruir la secuencia de eventos ante incidentes de seguridad.

Este change implementa la **capa de auditoría transversal** del sistema: un modelo `AuditLog` puramente append-only (sin update, sin delete lógico ni físico), un helper/decorator que estandariza el registro de acciones con códigos como `CALIFICACIONES_IMPORTAR`, `PADRON_CARGAR`, `COMUNICACION_ENVIAR`, etc., y el soporte completo de **impersonación** con trazabilidad que distingue al actor real del usuario impersonado.

## What Changes

- **Modelo `AuditLog`** (`E-AUD`): entidad append-only sin `TimeStampedMixin` (no tiene soft delete — el log nunca se elimina) pero sí `tenant_id` para aislamiento multi-tenant. Campos: `id` (UUID PK), `tenant_id` (FK → Tenant), `fecha_hora` (TIMESTAMPTZ), `actor_id` (FK → User), `impersonado_id` (FK → User, nullable), `materia_id` (FK → Materia, nullable), `accion` (string — código estandarizado), `detalle` (JSONB), `filas_afectadas` (integer), `ip` (string), `user_agent` (string).
- **Helper de auditoría**: función `audit(action_code, db, current_user, ...)` que construye y persiste un registro `AuditLog`. Puede usarse como llamada directa en servicios o como decorator/dependency opcional para endpoints.
- **Códigos de acción estandarizados** como constantes (`AUDIT_ACCIONES`): `CALIFICACIONES_IMPORTAR`, `PADRON_CARGAR`, `COMUNICACION_ENVIAR`, `ASIGNACION_MODIFICAR`, `LIQUIDACION_CERRAR`, `IMPERSONACION_INICIAR`, `IMPERSONACION_FINALIZAR`.
- **Soporte de Impersonación** (permiso `impersonacion:usar`):
  - La sesión bajo impersonación es distinguible: el `CurrentUser` incluye `impersonado_id` cuando está activa.
  - Las acciones bajo impersonación registran al actor real (`actor_id`) y al usuario impersonado (`impersonado_id`).
  - Cada inicio/fin de impersonación registra un evento `IMPERSONACION_INICIAR` / `IMPERSONACION_FINALIZAR`.
  - La impersonación nunca puede activarse alterando datos de la petición — es una acción explícita, permisada y auditada.
- **Endpoint impersonación**: `POST /api/v1/impersonacion/iniciar` y `POST /api/v1/impersonacion/finalizar`, protegidos con `require_permission("impersonacion:usar")`.
- **Endpoint audit log (solo lectura)**: `GET /api/v1/audit-log` con filtros por acción, fechas, actor, paginación. Acceso requiere `auditoria:consultar`.
- **Restricción append-only a nivel DB**: triggers o reglas que rechazan UPDATE/DELETE en la tabla `audit_log` (defensa en profundidad, además del soft delete ausente).
- **Alembic Migración 006**: creación de la tabla `audit_log` con el trigger/rule de protección append-only.
- **Actualización de `CurrentUser`**: agregar campo `impersonado_id: uuid.UUID | None` para sesiones bajo impersonación.
- **Seed del permiso `impersonacion:usar` y `auditoria:consultar`**: agregar el permiso al catálogo existente (migración 006) y asignarlo a los roles correspondientes (ADMIN, COORDINADOR según matriz).

**BREAKING**: ninguna tabla existente se modifica; solo se agregan nuevas entidades. Los endpoints existentes no cambian su comportamiento salvo que se les inyecte auditoría (lo cual es transparente para el caller).

## Capabilities

### New Capabilities
- `audit-log-model`: Entidad `AuditLog` con constraints append-only (sin UPDATE/DELETE) y su repositorio de solo creación + consulta.
- `audit-helper`: Función/decorator `audit()` para registrar acciones estandarizadas con código, detalle JSON, filas afectadas, IP y user-agent.
- `impersonacion`: Soporte completo de impersonación — endpoint iniciar/finalizar, sesión distinguible con `impersonado_id`, auditoría de cada evento, permiso `impersonacion:usar`.
- `audit-log-consulta`: Endpoint `GET /api/v1/audit-log` con filtros (acción, fechas, actor) paginados. Protegido con `auditoria:consultar`.

### Modified Capabilities
- `auth-login`: El schema `CurrentUser` se extiende con `impersonado_id: uuid.UUID | None`. La sesión bajo impersonación es distinguible en toda la cadena de dependencias.
- `catalogo-permisos`: Se agregan los permisos `impersonacion:usar` y `auditoria:consultar` al catálogo, con sus asignaciones en la matriz rol-permiso.

## Impact

- **Backend — models**: nuevo `app/models/audit_log.py` (sin `TimeStampedMixin`, sin soft delete, con `tenant_id`). Extensión de `app/schemas/auth.py` con campo `impersonado_id`.
- **Backend — repositories**: nuevo `app/repositories/audit_log_repository.py` (solo `create` + `get_many`; sin `update`, sin `soft_delete`).
- **Backend — services**: nuevo `app/services/audit_service.py` con `audit()` y constantes de acción. Actualización de `app/services/auth_service.py` para soportar impersonación.
- **Backend — routers**: nuevo `app/api/v1/routers/audit_log.py` y `app/api/v1/routers/impersonacion.py`.
- **Backend — dependencies**: actualización de `app/core/dependencies.py`: `get_current_user` devuelve `CurrentUser` con `impersonado_id` opcional. Nuevo middleware/dependency para capturar IP y user-agent.
- **Alembic Migración 006**: `create_audit_log` — tabla `audit_log` con trigger append-only + seed de permisos `impersonacion:usar` y `auditoria:consultar`.
- **Tests**: nueva suite con test de append-only (UPDATE/DELETE rechazados), atribución bajo impersonación, registro de acción con código + filas afectadas, filtros de consulta de audit log, y permiso `impersonacion:usar` efectivo.
- **Governance**: CRITICAL — audit log es el registro inmutable de toda acción sensible. La impersonación toca seguridad/auth. Cada diseño debe ser explícito.
