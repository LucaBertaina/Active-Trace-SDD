## 1. Modelos ORM ✅

- [x] 1.1 Crear `app/models/version_padron.py` con `VersionPadron` (id, tenant_id, materia_id, cohorte_id, cargado_por, cargado_at, activa, soft-delete mixins)
- [x] 1.2 Crear `app/models/entrada_padron.py` con `EntradaPadron` (id, version_id, tenant_id, usuario_id nullable, nombre, apellidos, email cifrado, email_hash, comision, regional, soft-delete mixins, +legajo, +dni)
- [x] 1.3 Agregar relaciones y export en `app/models/__init__.py`

## 2. Migración Alembic ✅

- [x] 2.1 Generar migración `007` con `version_padron` y `entrada_padron` (incluir índices: tenant_id, materia_id+cohorte_id, version_id, email_hash)
- [x] 2.2 Verificar `alembic upgrade head` y `alembic downgrade -1`

## 3. Schemas Pydantic ✅

- [x] 3.1 Crear `app/schemas/padron.py` con schemas: `VersionPadronOut`, `EntradaPadronOut`, `VersionPadronList`, `ImportPreviewRequest`, `ImportPreviewResponse`, `ImportConfirmRequest`, `ImportConfirmResponse`, `VaciarResponse`
- [x] 3.2 Todos los schemas con `model_config = ConfigDict(extra='forbid', from_attributes=True)`

## 4. Repositorios ✅

- [x] 4.1 Crear `app/repositories/version_padron_repository.py` con `VersionPadronRepository` (CRUD base + `get_active(materia_id, cohorte_id)` + `deactivate_others(materia_id, cohorte_id, exclude_version_id)`)
- [x] 4.2 Crear `app/repositories/entrada_padron_repository.py` con `EntradaPadronRepository` (CRUD base + `bulk_create(entries)` + `find_by_email_hash(hash)`)
- [x] 4.3 Registrar ambos en `app/repositories/__init__.py`

## 5. Cliente Moodle Web Services ✅

- [x] 5.1 Definir jerarquía de excepciones en `app/integrations/moodle_ws.py`: `MoodleWSError`, `MoodleWSConfigError`, `MoodleWSRetry`, `MoodleWSAuth`, `MoodleWSFault`
- [x] 5.2 Implementar `MoodleClient` con `__init__(tenant_id)`, `_get_token()`, `_get_base_url()`, `_call(method, params)` usando `httpx.AsyncClient`
- [x] 5.3 Implementar `get_enrolled_users(course_id)` → `core_enrol_get_enrolled_users`
- [x] 5.4 Implementar `get_users(criteria)` → `core_user_get_users`
- [x] 5.5 Implementar `get_grades(course_id, user_ids)` → `core_grades_get_grades` (esqueleto para C-10)
- [x] 5.6 Implementar retry decorator con backoff exponencial (3 intentos: 1s, 4s, 16s)
- [x] 5.7 Agregar `httpx` a `pyproject.toml`

## 6. Import XLSX/CSV (Parser) ✅

- [x] 6.1 Implementar `PadronFileParser` en `app/services/padron_file_parser.py` con detección de formato (`.xlsx`/`.csv`)
- [x] 6.2 Implementar detección de columnas por nombre normalizado (case-insensitive, accent-stripping)
- [x] 6.3 Implementar parseo de `.xlsx` con `openpyxl` (lectura de header + filas)
- [x] 6.4 Implementar parseo de `.csv` con auto-detección de delimitador y encoding
- [x] 6.5 Implementar validaciones: columnas obligatorias, límite 10MB, límite 10000 filas
- [x] 6.6 Implementar preview (primeras 20 filas) con warnings (email inválido, filas sin nombre, duplicados)
- [x] 6.7 Agregar `openpyxl` y `cchardet` a `pyproject.toml`

## 7. Servicios ✅

- [x] 7.1 Crear `app/services/padron_service.py` con `PadronService`:
  - `__init__(db, tenant_id, current_user_id, materia_id_filter)` — scoping
  - `preview_import(file)` — delega al parser, devuelve preview
  - `confirm_import(materia_id, cohorte_id, file)` — crea VersionPadron + EntradaPadron batch 500, desactiva anterior, audit
  - `listar_versiones(materia_id, cohorte_id)` — con filtro por permisos
  - `obtener_version(version_id)` — con entries paginados
  - `activar_version(version_id)` — desactiva otras, activa la solicitada
  - `vaciar_materia(materia_id, confirm)` — soft-delete con scope RN-04

- [x] 7.2 Implementar en `PadronService` la lógica de scoping:
  - PROFESOR: solo sus materias (vía AsignacionRepository), solo sus versiones (`cargado_por == current_user`)
  - COORDINADOR: todas las materias del tenant, todas las versiones

- [x] 7.3 Implementar en `PadronService` el desactivado atómico de versión anterior con `FOR UPDATE` (race condition protection)

- [x] 7.4 Implementar en `PadronService` el registro de auditoría `AUDIT_PADRON_CARGAR` en import, activación y vaciado

- [x] 7.5 Sync Moodle implementado directamente en `app/workers/padron_sync.py` (función `sync_materia_from_moodle` + `run_sync_cycle` + `periodic_sync_loop`). No se creó `MoodleSyncService` separado — la lógica vive en el worker, que es su consumidor natural.

## 8. Router (Endpoints API) ✅

- [x] 8.1 Crear `app/api/v1/routers/padron.py`:
  - `GET /api/v1/padron/versiones` — lista versiones (guard: `calificaciones:importar`)
  - `GET /api/v1/padron/versiones/{version_id}` — detalle con entries (guard: `calificaciones:importar`)
  - `POST /api/v1/padron/versiones/{version_id}/activar` — activar versión (guard: `calificaciones:importar`)
  - `POST /api/v1/padron/preview` — preview import (guard: `calificaciones:importar`)
  - `POST /api/v1/padron/import` — confirm import (guard: `calificaciones:importar`)
  - `POST /api/v1/padron/sync-moodle` — sync on-demand (guard: `calificaciones:importar`)
  - `DELETE /api/v1/padron/materia/{materia_id}/vaciar` — vaciar datos (guard: `calificaciones:importar`, requiere `confirm=true`)

- [x] 8.2 Registrar router en `app/api/v1/routers/__init__.py`

## 9. Worker — Sync Nocturna ✅

- [x] 9.1 Worker `app/workers/padron_sync.py` con `periodic_sync_loop()` que ejecuta `run_sync_cycle()` en loop infinito
- [x] 9.2 Lógica de "saltear materias modificadas por humano en últimas 24h"
- [x] 9.3 Intervalo configurable via `MOODLE_SYNC_INTERVAL_HOURS` (env var, default 6) en `config.py`

## 10. Tests ✅ (126 tests)

- [x] 10.1 Tests de modelo: crear `VersionPadron`, `EntradaPadron`, verificar tenant isolation, soft-delete cascade
- [x] 10.2 Tests de versionado: activar nueva versión desactiva la anterior, atomicidad en concurrencia
- [x] 10.3 Tests de repositorio: `get_active()`, `deactivate_others()`, `bulk_create()`, scoping por tenant
- [x] 10.4 Tests de import xlsx/csv: preview detecta columnas, preview rechaza archivos inválidos, confirm crea versión + entries, entrada sin usuario_id funciona
- [x] 10.5 Tests de MoodleClient: mock HTTP con respuestas exitosas, timeout → MoodleWSRetry, 401 → MoodleWSAuth, 500 → MoodleWSError
- [x] 10.6 Tests de `PadronService`: scoping (PROFESOR ve solo su materia, COORDINADOR ve todas), vaciar respeta RN-04
- [x] 10.7 Tests de auditoría: import genera `PADRON_CARGAR`, vaciar también
- [x] 10.8 Tests de integración (smoke): endpoint preview + import + listar versiones E2E
