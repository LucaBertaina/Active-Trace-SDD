## Why

C-11 ya nos da la capacidad de detectar alumnos atrasados y generar reportes de análisis. Pero identificar el problema es solo la mitad: el docente necesita **actuar** sobre esos datos, comunicándose con los alumnos para recuperarlos. Hoy no existe ningún mecanismo de comunicación saliente desde el sistema. Este change construye la cola de comunicaciones completa: desde la redacción con preview obligatorio (RN-16), pasando por el envío masivo asíncrono con cola de estados (RN-15), hasta la aprobación humana configurable por tenant (RN-17). Cerramos el loop: detectar → comunicar → recuperar.

## What Changes

- **Nuevo modelo `Comunicacion`** con `destinatario` cifrado (AES-256/Fernet), `lote_id` para tracking de envíos masivos, y estados `Pendiente | Enviando | Enviado | Error | Cancelado` (RN-15).
- **Nuevo endpoint de preview** `POST /api/v1/comunicaciones/preview` — genera vista previa del asunto + cuerpo con variables de template sustituidas (RN-16). Guard: `comunicacion:enviar`.
- **Nuevo endpoint de envío masivo** `POST /api/v1/comunicaciones/enviar` — encola mensajes en estado `Pendiente`. Guard: `comunicacion:enviar`.
- **Nuevo endpoint de aprobación/rechazo** `PATCH /api/v1/comunicaciones/{lote_id}/aprobar` y `PATCH /api/v1/comunicaciones/{lote_id}/rechazar` — transiciona lotes completos o mensajes individuales entre Pendiente → Enviando / Cancelado. Guard: `comunicacion:aprobar`.
- **Nuevo endpoint de cancelación** `PATCH /api/v1/comunicaciones/{id}/cancelar` — cancela un mensaje Pendiente antes de ser enviado.
- **Nuevo worker asíncrono de despacho** — `_communication_dispatch_loop()` que corre como TaskGroup dentro de `workers/main.py`. Consume mensajes Pendiente (eligibles), los transiciona a Enviando → Enviado/Error.
- **Nuevo permiso `comunicacion:enviar`** asignado a PROFESOR (scope propio), COORDINADOR, ADMIN.
- **Nuevo permiso `comunicacion:aprobar`** asignado a COORDINADOR, ADMIN.
- **Nuevas constantes de auditoría**: `COMUNICACION_ENVIAR`, `COMUNICACION_APROBAR`, `COMUNICACION_RECHAZAR`.
- **Nueva migración Alembic** con tabla `comunicacion`.
- **Configuración por tenant**: flag `requiere_aprobacion_masiva` (boolean) en tabla `Tenant` — controla si los envíos requieren aprobación antes del despacho.

## Capabilities

### New Capabilities

- `comunicacion-model`: Modelo `Comunicacion` ORM con cifrado de destinatario, enum de estados, `lote_id`, FK a `Tenant`, `Materia`, `Usuario`. Incluye migración Alembic.
- `comunicacion-preview`: Generación de preview con sustitución de template variables (`{{alumno.nombre}}`, `{{alumno.apellido}}`, `{{materia.nombre}}`). Endpoint `POST /api/v1/comunicaciones/preview`.
- `comunicacion-queue`: Enqueue masivo de comunicaciones con resolución de destinatarios desde `EntradaPadron`. Endpoint `POST /api/v1/comunicaciones/enviar`. Estados Pendiente → Enviando → Enviado/Error.
- `comunicacion-dispatch`: Worker asíncrono que consume la cola de Pendiente, envía emails (SMTP o mock), y actualiza estados. Integrado en `workers/main.py` como loop adicional.
- `comunicacion-approval`: Aprobación/rechazo humana de lotes o mensajes individuales. Configurable por tenant. Endpoints `PATCH /api/v1/comunicaciones/{lote_id}/aprobar` y `.../rechazar`.
- `comunicacion-cancel`: Cancelación de mensajes Pendiente antes del envío. Endpoint `PATCH /api/v1/comunicaciones/{id}/cancelar`.

### Modified Capabilities

- *(ninguna — es el primer módulo de comunicaciones)*

## Impact

- **Backend**: 
  - Nuevo modelo `Comunicacion` en `app/models/comunicacion.py`
  - Nuevo repositorio `app/repositories/comunicacion_repository.py`
  - Nuevo service `app/services/comunicacion_service.py` (toda la lógica de negocio)
  - Nuevo router `app/api/v1/routers/comunicaciones.py`
  - Nuevos schemas `app/schemas/comunicacion.py`
  - Nuevo worker `app/workers/comunicacion_dispatch.py`
  - Modificación en `app/workers/main.py` — agregar `_communication_dispatch_loop()` al TaskGroup
  - Nuevas constantes de auditoría en `app/services/audit_service.py`
- **Base de datos**: Migración Alembic `00N: comunicacion` con tabla `comunicacion`. Posible migración adicional para agregar `requiere_aprobacion_masiva` a `Tenant`.
- **Permisos**: Nuevos permisos `comunicacion:enviar` y `comunicacion:aprobar` en seed de RBAC. Asignar a roles según matriz: `comunicacion:enviar` → PROFESOR (scope propio), COORDINADOR, ADMIN; `comunicacion:aprobar` → COORDINADOR, ADMIN.
- **Dependencias nuevas**: `aiosmtplib` para envío SMTP async (o librería similar). Evaluar si se usa mock de email para MVP.
- **Worker infra**: El worker existente (C-01) ya corre como proceso separado con asyncio TaskGroup — el nuevo dispatch loop se integra como otra tarea concurrente.
