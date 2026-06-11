## Context

activia-trace necesita un mecanismo para registrar qué estudiantes están habilitados para cursar una materia en un período dado. Este "padrón de alumnos" es el prerrequisito del flujo central: sin padrón no se pueden importar calificaciones (C-10), detectar atrasados (C-11) ni comunicarse (C-12).

El proyecto ya tiene implementados C-01 (foundation), C-02 (core-models + tenancy), C-03 (auth JWT + 2FA), C-04 (RBAC), C-05 (audit-log), C-06 (estructura-académica) y C-07 (usuarios-y-asignaciones). Existen los modelos `Materia`, `Cohorte`, `Usuario` (con PII cifrada), el repositorio base con tenant isolation, el servicio de auditoría con la constante `AUDIT_PADRON_CARGAR` ya definida, y el RBAC con `calificaciones:importar` disponible.

La integración con Moodle Web Services es un cliente desde cero — hoy solo existe el placeholder `integrations/__init__.py`. El worker de background existe como entrypoint no-op (C-01) y se extiende en este change para tareas programadas.

---

## Goals / Non-Goals

**Goals:**

- Modelo versionado de padrón (`VersionPadron` + `EntradaPadron`) con tenant isolation y soft-delete.
- Import manual `.xlsx`/`.csv` con vista previa (columnas detectadas, primeras N filas) y confirmación en dos pasos.
- Cliente Moodle Web Services (`integrations/moodle_ws.py`) con soporte para `core_enrol_get_enrolled_users`, `core_user_get_users`.
- Sincronización on-demand (endpoint API) y nocturna programada (worker).
- Endpoint para vaciar datos de padrón de una materia, scope-isolated por usuario (RN-04).
- Audit log con `PADRON_CARGAR` en todas las operaciones de import.
- Guard `calificaciones:importar` en todos los endpoints de escritura del padrón.
- Migración Alembic `007` con tablas `version_padron` y `entrada_padron`.

**Non-Goals:**

- Import de calificaciones desde Moodle (→ C-10).
- Detección de atrasados (→ C-11).
- Sync de actividades/grade items desde Moodle (→ C-10).
- Frontend de importación (→ C-22).
- Worker de comunicaciones con cola de envío (→ C-12).

---

## Decisions

### D1 — Estrategia de versionado: snapshot completo (cierra ADR-005)

| Alternativa | Veredicto |
|-------------|-----------|
| **Snapshot completo** — cada import crea una nueva `VersionPadron` con todas las `EntradaPadron`. Al activar la nueva, la anterior se desactiva automáticamente. | ✅ **Elegido** |
| Deltas — solo se persisten los cambios respecto a la versión anterior. | Descartado: complejidad alta (diff, merge, rollback) sin beneficio real para el caso de uso. El padrón típico tiene ~30-200 entradas; el volumen es bajo y el snapshot es fácil de auditar y depurar. |

**Regla de activación**: al crear una nueva versión con `activa=True`, el sistema ejecuta `UPDATE version_padron SET activa = false WHERE materia_id = X AND cohorte_id = Y AND activa = true` en la misma transacción. Esto garantiza atomicidad: nunca hay dos versiones activas simultáneas.

### D2 — `EntradaPadron.usuario_id` nullable

El alumno puede no tener cuenta en el sistema al momento de la importación del padrón. La vinculación se resuelve post-hoc mediante:
- **Match por email**: si el email cifrado de la `EntradaPadron` coincide con el email cifrado de un `Usuario` con rol ALUMNO, se actualiza `usuario_id` automáticamente.
- **Match manual**: un endpoint permite a COORDINADOR vincular una entrada sin usuario a un alumno existente.

Esto se implementa como un job opcional post-import (no bloqueante para la importación).

### D3 — Cliente Moodle WS: arquitectura

```
┌─────────────────────────────────────────────────────┐
│                 moodle_ws.py                        │
│                                                     │
│  MoodleClient(tenant_id)                            │
│  ├── _get_token()          → MOODLE_WS_TOKEN per   │
│  │                           tenant (desde config)  │
│  ├── _get_base_url()       → MOODLE_WS_URL per     │
│  │                           tenant                 │
│  ├── _call(method, params) → wrapper HTTP POST     │
│  │                           al wsfunction          │
│  ├── get_enrolled_users(course_id)                  │
│  │   → list[dict]  (core_enrol_get_enrolled_users)  │
│  ├── get_users(criteria)                            │
│  │   → list[dict]  (core_user_get_users)            │
│  └── get_grades(course_id, user_ids)                │
│      → list[dict]  (core_grades_get_grades)         │
│                                                     │
│  Manejo de errores:                                 │
│  - Timeout / ConnectionError → raise MoodleWSRetry  │
│  - HTTP 4xx (token inválido) → raise MoodleWSAuth   │
│  - HTTP 5xx → raise MoodleWSError + retry (3×)     │
│  - Error de Moodle en body → raise MoodleWSFault    │
└─────────────────────────────────────────────────────┘
```

**Implementación**: clase aislada, sin dependencia de FastAPI (reutilizable desde worker). Usa `httpx.AsyncClient` con timeout configurable. Las excepciones personalizadas mapean a `HTTPException(502)` desde el servicio orquestador.

### D4 — Import XLSX/CSV: flujo en dos pasos (preview + confirm)

```
Paso 1: POST /api/v1/padron/preview
  Body: multipart file (.xlsx/.csv)
  Procesamiento:
    1. Detectar formato por extensión/content-type
    2. Parsear header → columnas detectadas
       - Busca columnas: nombre, apellido(s), email, comision, regional
       - Las columnas se matchean por nombre normalizado (tolower, sin acentos, sin espacios)
       - Columnas obligatorias: nombre, apellidos, email
       - Columnas opcionales: comision, regional
    3. Leer primeras 20 filas como preview
    4. Validaciones tempranas:
       - Email inválido → warning (no bloqueante)
       - Fila sin nombre → warning
       - Más de 5000 filas → warning (limite duro: 10000)
  Response: { columnas_detectadas, filas (preview), total_filas, advertencias }

Paso 2: POST /api/v1/padron/import
  Body: { materia_id, cohorte_id, archivo_id (uuid del upload) }
  Procesamiento:
    1. Re-procesar el archivo completo
    2. Crear VersionPadron(activa=true)
    3. Bulk insert de EntradaPadron (batch de 500)
    4. Desactivar versión anterior (misma transacción)
    5. Audit: PADRON_CARGAR con filas_afectadas
  Response: { version_id, total_entradas, ... }
```

**Librerías**: `openpyxl` (`.xlsx`), módulo estándar `csv` (`.csv` con encoding detection vía `chardet` o `cchardet`).

### D5 — Vaciar datos de materia (F1.5, RN-04)

`DELETE /api/v1/padron/materia/{materia_id}/vaciar`

- Scope: solo las versiones cuyo `cargado_por == usuario_actual`. Esto implementa RN-04 (scope `usuario_id × materia_id`).
- Efecto: soft-delete de todas las `VersionPadron` del usuario para esa materia, y cascade soft-delete de sus `EntradaPadron`.
- El COORDINADOR tiene una variante que permite vaciar cualquier materia (scope global).

Alternativa descartada: hard delete. Se descarta porque viola la regla de soft-delete siempre (ARQUITECTURA.md §3).

### D6 — Moodle sync nocturna: integración con worker

El worker existente (`workers/main.py`, entrypoint no-op) se extiende con:

- Un loop de tareas programadas usando `asyncio.sleep` + intervalo configurable (ej: cada 6 horas).
- Para cada tenant con `MOODLE_WS_URL` y `MOODLE_WS_TOKEN` configurados:
  1. Obtener materias activas del tenant.
  2. Para cada materia, llamar a `MoodleClient.get_enrolled_users(course_id=moodle_id_materia)`.
  3. Mapear a `VersionPadron` + `EntradaPadron`.
  4. Si ya existe una versión activa importada por el worker, actualizarla (upsert); si no, crear nueva.
  5. Registrar audit `PADRON_CARGAR` con origen `"moodle_sync"`.

**Sync on-demand**: endpoint `POST /api/v1/padron/sync-moodle` que ejecuta el mismo flujo de forma síncrona (con timeout de 60s).

### D7 — Permisos y scoping

| Endpoint | Guard |
|----------|-------|
| `POST /api/v1/padron/preview` | `calificaciones:importar` |
| `POST /api/v1/padron/import` | `calificaciones:importar` |
| `GET /api/v1/padron/versiones` | `calificaciones:importar` (propias) |
| `GET /api/v1/padron/versiones/{id}` | `calificaciones:importar` (propias) |
| `DELETE /api/v1/padron/materia/{id}/vaciar` | `calificaciones:importar` (propias) |
| `POST /api/v1/padron/sync-moodle` | `calificaciones:importar` |

**Scoping**: PROFESOR ve solo las materias donde tiene asignación vigente (vía `Asignacion`). COORDINADOR ve todas las materias del tenant. Esto se resuelve en el service consultando `AsignacionRepository` con el `usuario_id` del JWT. ADMIN tiene acceso global.

### D8 — Cifrado de email

`EntradaPadron.email` se almacena cifrado con AES-256 (Fernet) usando `encrypt_email` de `app.core.security`. La búsqueda para match con `Usuario` se hace contra `hash_email` (SHA-256 del email normalizado), que se almacena en una columna adicional `email_hash` en `EntradaPadron`.

---

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Moodle WS timeout o caída del LMS** durante sync nocturna | Retry 3× con backoff exponencial (1s, 4s, 16s). Si persiste, se saltea la materia y se loguea warning. El sync on-demand lanza `HTTPException(502)` al usuario. |
| **Archivo malicioso .xlsx/.csv** (zip bomb, macros) | `openpyxl` no ejecuta macros. Límite estricto de 10000 filas y 10MB. Validación de tipo MIME. |
| **Race condition en activación de versión** (dos imports simultáneos) | La desactivación de versión anterior + creación de nueva ocurre en una sola transacción DB con `FOR UPDATE` sobre `version_padron` para la materia×cohorte (locking optimista). |
| **Email duplicado en el mismo padrón** | El import detecta duplicados y emite warning. Se importan igual pero se marcan para revisión manual. |
| **Worker nocturno compite con import manual** | La sync nocturna ignora materias cuyo padrón fue modificado por un humano en las últimas 24h (timestamp `cargado_at`). |
| **Moodle WS token vencido** | `MoodleWSAuth` se propaga como error 502 + mensaje claro al ADMIN para renovar credenciales. |

---

## Migration Plan

1. **Migración Alembic `007`**: crear tablas `version_padron` y `entrada_padron`.
2. **Deploy secuencial**: migración → nuevo código (backward compatible).
3. **Rollback**: `alembic downgrade -1` elimina ambas tablas. Sin pérdida de datos porque no hay producción aún.
4. **Variables de entorno**: agregar `MOODLE_WS_URL` y `MOODLE_WS_TOKEN` al `.env.example` como variables multi-tenant (ya previstas en `docs/ARQUITECTURA.md`).

---

## Open Questions

- **OQ-01**: ¿Necesitamos soporte para `.xls` (legacy Excel) o solo `.xlsx`? Por ahora solo `.xlsx` y `.csv`. Si surge necesidad, se agrega `xlrd` después.
- **OQ-02**: Sync nocturna: ¿usar scheduler simple (asyncio.sleep) o librería tipo `APScheduler`/`arq`? Por ahora `asyncio.sleep` con intervalo — si la carga crece se migra a scheduler dedicado.
- **OQ-03**: ¿Qué ocurre con las `EntradaPadron` cuyo `usuario_id` se vincula después? ¿Re-procesamos calificaciones históricas? Se resuelve en C-10 (calificaciones), no aquí.
