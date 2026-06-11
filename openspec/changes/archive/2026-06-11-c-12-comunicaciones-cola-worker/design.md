## Context

activia-trace ya tiene el flujo central completo de importación → análisis (C-01 a C-11): foundation, tenancy, auth, RBAC, audit-log, estructura académica, usuarios/asignaciones, equipos, padrón, calificaciones/umbral, y análisis de atrasados con reportes y monitores. El worker de background ya existe como proceso separado con asyncio TaskGroup (heartbeat + periodic_sync_loop de padrones).

El módulo de comunicaciones es el paso final del flujo central del PROFESOR (FL-02, pasos 7-8): detectar atrasados → comunicarse con ellos. También introduce el flujo de aprobación administrativa (FL-04) para envíos masivos.

**Restricciones conocidas:**
- `destinatario` debe ir cifrado en reposo (AES-256/Fernet), consistente con el patrón de PII de C-02.
- Multi-tenancy: cada operación scopea por `tenant_id` desde el JWT (patrón existente).
- Soft delete: aplica `TimeStampedMixin` y `TenantScopedMixin`.
- El worker corre como parte del proceso existente (no Celery, no ARQ — asyncio puro).
- Sistema de email real no implementado en MVP: se usa mock/simulación.

---

## Goals / Non-Goals

**Goals:**

- Modelo `Comunicacion` con cifrado de destinatario, enum de estados, `lote_id` para tracking de envíos masivos, `template_vars` JSONB nullable.
- Máquina de estados: Pendiente → Enviando → Enviado | Error, con ruta de cancelación Pendiente → Cancelado (RN-15).
- Preview obligatorio con sustitución de template variables (RN-16). Endpoint `POST /api/v1/comunicaciones/preview`.
- Enqueue masivo de mensajes desde una lista de alumnos → se resuelven emails desde `EntradaPadron`. Endpoint `POST /api/v1/comunicaciones/enviar`.
- Worker asíncrono de despacho integrado en `workers/main.py` como un loop adicional en el TaskGroup.
- Aprobación humana configurable por tenant (flag `requiere_aprobacion_masiva`). Endpoints de aprobar/rechazar lote o individual.
- Cancelación de mensajes Pendiente antes del envío.
- Nuevos permisos `comunicacion:enviar` (PROFESOR scope propio, COORDINADOR, ADMIN) y `comunicacion:aprobar` (COORDINADOR, ADMIN).
- Auditoría: `COMUNICACION_ENVIAR`, `COMUNICACION_APROBAR`, `COMUNICACION_RECHAZAR`.
- Migración Alembic `00N: comunicacion`.
- Tests: máquina de estados, preview, enqueue, aprobación, worker, cifrado, permisos.

**Non-Goals:**

- Frontend de comunicaciones (→ C-22).
- Sistema de email real con SMTP configurable en MVP — se implementa con `EmailSender` abstracto con mock por defecto (log + state update). La integración SMTP real es configurable vía settings pero no requerida para aprobación del change.
- Mensajería interna entre usuarios del sistema (→ C-20).
- Sistema de templates con editor visual — las variables se sustituyen en el service, el frontend envía el cuerpo ya renderizado o con vars para render server-side.
- Historial de envíos avanzado (reintentos, cola de dead letters) — el worker intenta una vez, si falla queda en Error. Reintento manual vía re-enqueue.
- Colas externas (Redis, RabbitMQ) — la cola es la tabla PostgreSQL, el worker es un loop asyncio polling.

---

## Decisions

### D1 — Modelo `Comunicacion` con template_vars y sustitución server-side

| Alternativa | Veredicto |
|-------------|-----------|
| **Sustitución server-side**: el frontend envía `asunto_template` + `cuerpo_template` con `{{...}}` y `template_vars` por alumno. El service resuelve las variables y almacena el resultado final en `asunto`/`cuerpo` ya sustituidos. | ✅ **Elegido** |
| Sustitución client-side: el frontend resuelve las variables y envía el texto final | Descartado: inconsistencia (cada frontend podría resolver distinto), expone lógica de negocio al cliente, y dificulta auditoría (no se sabe qué se envió realmente). |
| Almacenar template sin resolver + vars en JSONB, resolver en el worker al enviar | Descartado: si el worker falla después de resolver, no queda rastro de qué se envió. Además, la auditoría necesita el contenido final. |

**Implementación**: 
- `Comunicacion.asunto` y `Comunicacion.cuerpo` almacenan el **texto final ya sustituido**.
- `Comunicacion.template_vars` (JSONB nullable) guarda las variables originales usadas para la sustitución (traza).
- El preview (`POST /api/v1/comunicaciones/preview`) recibe `asunto_template`, `cuerpo_template`, y `destinatarios[]` con `template_vars`. Devuelve un preview por destinatario con el texto ya sustituido.

### D2 — Máquina de estados

```
Pendiente ──→ Enviando ──→ Enviado
    │                        Error
    │
    └──→ Cancelado
```

Transiciones permitidas (validadas en service + DB trigger opcional):

| Desde | Hacia | Quién/Cuándo |
|-------|-------|--------------|
| Pendiente | Enviando | Worker dispatch loop, O aprobación si no requiere_aprobacion_masiva |
| Pendiente | Cancelado | Usuario con `comunicacion:enviar` (cancelación manual), O aprobador rechaza |
| Enviando | Enviado | Worker después de send exitoso |
| Enviando | Error | Worker después de send fallido |
| Pendiente | Enviando | Aprobador acepta (si requiere_aprobacion_masiva) |

Transiciones NO permitidas (lanzan `ValueError`):
- Enviado/Error → cualquier estado (inmutable después de procesado)
- Cancelado → cualquier estado
- Enviando → Cancelado (el worker ya lo tomó)

### D3 — Aprobación configurable por tenant

Flag `requiere_aprobacion_masiva` en modelo `Tenant`:
- `false` (default): los mensajes encolados pasan directamente a Enviando cuando el worker los pickea.
- `true`: los mensajes quedan en Pendiente hasta que un usuario con `comunicacion:aprobar` los apruebe explícitamente (por lote o individualmente).

El worker filtra Pendientes elegibles con:
```sql
WHERE estado = 'Pendiente'
  AND (tenant.requiere_aprobacion_masiva = false OR comunicacion.aprobado_por IS NOT NULL)
```

### D4 — Worker dispatch: polling loop sobre PostgreSQL

| Alternativa | Veredicto |
|-------------|-----------|
| **Polling loop asyncio**: el worker hace `SELECT ... FOR UPDATE SKIP LOCKED` cada N segundos, procesa en batches | ✅ **Elegido** |
| LISTEN/NOTIFY de PostgreSQL | Descartado: complejidad adicional, requiere canales por tenant, no necesario para volúmenes esperados (cientos de mensajes/día). |
| Redis Queue / Celery / ARQ | Descartado por ADR-003: dependencia externa innecesaria para el volumen esperado. |

**Implementación**:
- `_communication_dispatch_loop()` en `workers/comunicacion_dispatch.py`.
- Configurable `DISPATCH_INTERVAL_SECONDS` (default 10s).
- Batch size: 20 mensajes por ciclo.
- Usa `SELECT ... FOR UPDATE SKIP LOCKED` para evitar contención entre múltiples réplicas del worker (futuro).
- Por cada mensaje: decrypt `destinatario` → send → update estado.
- `EmailSender` abstracto: interfaz `async def send(recipient: str, subject: str, body: str) -> bool`. Implementación mock: log + return True. Implementación SMTP: configurable vía settings.

### D5 — Cifrado de destinatario

Se reusa el helper `encrypt_value` / `decrypt_value` de C-02 (AES-256 con Fernet).
- `Comunicacion.destinatario` se almacena cifrado.
- El worker descifra solo al momento del envío.
- Nunca se expone el email plano en logs ni respuestas API.
- El preview devuelve el email parcialmente oculto (ej: `l***@example.com`) para verificación visual.

### D6 — Resolución de destinatarios desde EntradaPadron

El endpoint de envío masivo recibe una lista de `entrada_padron_id[]` o filtros (materia + cohorte).
- Para cada entrada, resuelve `EntradaPadron.email` (cifrado) y lo descifra para crear el registro `Comunicacion`.
- Si `EntradaPadron.usuario_id` no es nulo, también puede resolver desde `Usuario.email` (consistencia: el email del padrón es la fuente de verdad para comunicaciones).
- Política: se usa `EntradaPadron.email` siempre (desnormalizado en el padrón, que es la foto del momento).

### D7 — Template variables

Variables soportadas (resueltas server-side antes de almacenar):

| Variable | Fuente |
|----------|--------|
| `{{alumno.nombre}}` | `EntradaPadron.nombre` |
| `{{alumno.apellido}}` | `EntradaPadron.apellidos` |
| `{{materia.nombre}}` | `Materia.nombre` |
| `{{docente.nombre}}` | `Usuario.nombre` + `apellidos` (quien envía) |

El service recibe un dict `template_vars` por destinatario, que puede contener valores adicionales. Si una variable no se resuelve, se deja literal (no se reemplaza).

### D8 — Estructura del router

```
POST   /api/v1/comunicaciones/preview          → preview (RN-16)
POST   /api/v1/comunicaciones/enviar           → enqueue masivo
PATCH  /api/v1/comunicaciones/{id}/cancelar    → cancelar individual
GET    /api/v1/comunicaciones/lotes            → listar lotes del tenant
GET    /api/v1/comunicaciones/lotes/{lote_id}  → detalle de un lote
PATCH  /api/v1/comunicaciones/lotes/{lote_id}/aprobar   → aprobar lote
PATCH  /api/v1/comunicaciones/lotes/{lote_id}/rechazar   → rechazar lote
```

Guards:
- `comunicacion:enviar` en preview, enviar, cancelar, GET lotes.
- `comunicacion:aprobar` en aprobar/rechazar.
- Scope propio para PROFESOR: solo puede enviar a alumnos de materias donde tiene asignación activa.

### D9 — Auditoría

| Acción | Código | Detalle |
|--------|--------|---------|
| Enqueue masivo | `COMUNICACION_ENVIAR` | `lote_id`, `cantidad`, `materia_id` |
| Aprobar lote | `COMUNICACION_APROBAR` | `lote_id`, `aprobados`, `rechazados` |
| Rechazar lote | `COMUNICACION_RECHAZAR` | `lote_id`, `motivo` (opcional) |
| Cancelar individual | `COMUNICACION_ENVIAR` | `comunicacion_id`, `estado: cancelado` |

Las constantes se agregan al catálogo de `audit_service.py`.

### D10 — Schema Pydantic

Todos los schemas con `model_config = ConfigDict(extra='forbid', from_attributes=True)`.

Schemas clave:
- `ComunicacionPreviewRequest`: `asunto_template`, `cuerpo_template`, `destinatarios[]` con `template_vars`
- `ComunicacionPreviewResponse`: `previews[]` con `destinatario` (ofuscado), `asunto`, `cuerpo`
- `ComunicacionEnviarRequest`: `materia_id`, `entrada_padron_ids[]`, `asunto_template`, `cuerpo_template`, `template_vars_defaults`
- `ComunicacionResponse`: `id`, `destinatario` (ofuscado), `asunto`, `estado`, `lote_id`, `enviado_at`, `error_msg`
- `ComunicacionLoteResponse`: `lote_id`, `total`, `pendientes`, `enviados`, `errores`, `cancelados`, `fecha_creacion`

---

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Polling DB como cola** — si el volumen de mensajes crece (ej: 10k+ por hora), el polling sobre PostgreSQL puede ser ineficiente | El `SELECT FOR UPDATE SKIP LOCKED` con batch size fijo minimiza contención. Si el volumen escala, se evalúa migrar a cola dedicada (Redis/ARQ) como ADR-003 futuro. Para el volumen esperado (~100-200 mensajes/día por tenant), es más que suficiente. |
| **Worker sin at-least-once delivery** — si el worker crashea entre Enviando y la actualización a Enviado/Error, el mensaje queda atorado en Enviando | Timeout de stuck: el worker marca como Error los mensajes en estado Enviando por más de N minutos (configurable, default 5). En la siguiente iteración, los reintenta o los deja en Error para revisión manual. |
| **Sin sistema de email real en MVP** — las pruebas de integración no verifican entrega real | El `EmailSender` abstracto permite switchear implementación sin cambiar lógica. Los tests usan el mock. La integración SMTP se configura vía settings y se testea en stage. |
| **Cifrado de destinatario** — si la clave de cifrado rota, los mensajes históricos no pueden descifrarse | El helper de C-02 ya soporta key rotation con prefijo de versión (Fernet multi-key). El worker intenta descifrar con la clave actual; si falla, prueba con claves anteriores del key ring. |
| **Aprobación por lote vs individual** — si se aprueba un lote con algunos mensajes inválidos | El endpoint de aprobar lote transiciona SOLO los mensajes Pendiente del lote. Los que ya están Cancelados o Enviados/Error se ignoran (idempotente). |

---

## Migration Plan

1. **Seed de permisos**: agregar `comunicacion:enviar` y `comunicacion:aprobar` al script de seed RBAC (migración existente o seed migration nueva). Asignar según matriz en [03_actores_y_roles.md](../../../knowledge-base/03_actores_y_roles.md) §3.3.
2. **Migración Alembic 00N**: crear tabla `comunicacion` con FK a `tenant`, `user` (enviado_por), `materia`. Agregar columna `requiere_aprobacion_masiva` a `Tenant` (default false) — OJO: puede requerir migración separada si la tabla Tenant ya existe con datos.
3. **Constantes de auditoría**: agregar `AUDIT_COMUNICACION_ENVIAR`, `AUDIT_COMUNICACION_APROBAR`, `AUDIT_COMUNICACION_RECHAZAR` al catálogo en `audit_service.py`.
4. **Código**: modelo → repositorio → service → schemas → router → worker dispatch → registro en main.py.
5. **Deploy**: nuevo código + migración. Sin downtime: worker nuevo loop arranca al reiniciar el proceso.
6. **Rollback**: revertir commit + `openspec archive`. Para datos: los registros de `Comunicacion` existentes se conservan (soft delete no aplica aquí — son históricos). Permisos nuevos se limpian con DELETE de la matriz.

---

## Open Questions

- **OQ-01**: `requiere_aprobacion_masiva` — ¿es un flag binario en `Tenant` o debería ser configurable por tipo de comunicación (ej: recordatorios automáticos no requieren aprobación, pero mensajes masivos sí)? Por ahora: flag binario en Tenant. Se puede refinar a futuro.
- **OQ-02**: Scope propio de PROFESOR en `comunicacion:enviar` — ¿el profesor puede enviar SOLO a alumnos de materias donde tiene asignación activa, o a cualquier alumno del tenant? Por ahora: solo a sus propias materias (alcance `propio`), verificado por `Asignacion` activa del usuario en esa materia.
- **OQ-03**: ¿El worker debe soportar múltiples réplicas desde el día 1? `SELECT FOR UPDATE SKIP LOCKED` lo hace seguro para múltiples instancias, pero en MVP solo corre una instancia del worker. Se implementa SKIP LOCKED desde el inicio para ser forward-compatible.
- **OQ-04**: ¿Se necesita un email sender real para aprobar el change, o alcanza con el mock? Alcanza con mock + interfaz abstracta. La implementación SMTP se documenta como tarea post-MVP.
