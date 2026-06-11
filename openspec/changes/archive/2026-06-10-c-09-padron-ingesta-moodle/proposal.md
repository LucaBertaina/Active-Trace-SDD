## Why

El padrón de alumnos es la base del flujo académico: sin saber qué alumnos cursan una materia, no se pueden importar calificaciones, detectar atrasados ni comunicarse con ellos. Hoy el sistema no tiene un mecanismo para cargar el listado de estudiantes habilitados por materia y cohorte. Este change implementa el modelo versionado de padrón, la importación manual via `.xlsx`/`.csv` con vista previa, y el cliente Moodle Web Services para sincronización automatizada. Sin este change, el flujo central del PROFESOR (C-10 y siguientes) no puede operar.

## What Changes

- **Nuevos modelos** `VersionPadron` y `EntradaPadron` con versionado: al activar una nueva versión, la anterior se desactiva (no se borra). `EntradaPadron.usuario_id` puede ser nulo para alumnos sin cuenta registrada.
- **Import de padrón manual**: endpoints para subir archivo `.xlsx`/`.csv`, generar vista previa (columnas detectadas, filas), confirmar importación. Guard `calificaciones:importar` en endpoints de import.
- **Cliente Moodle Web Services** (`integrations/moodle_ws.py`): consumir API estándar de Moodle (`core_enrol_get_enrolled_users`, `core_user_get_users`, etc.) para sincronizar padrón. Sync nocturna programada + sync on-demand.
- **Fallback manual**: si el tenant no expone Moodle WS o hay error, se usa el flujo de import `.xlsx`/`.csv`.
- **Vaciar datos de materia** (F1.5, RN-04): endpoint para eliminar todas las entradas de padrón de una materia para el usuario actual (scope-isolated).
- **Auditoría**: evento `PADRON_CARGAR` en el audit log para todas las operaciones de import.
- **Migración Alembic `007`**: tablas `version_padron`, `entrada_padron`.

## Capabilities

### New Capabilities
- `padron-model`: Modelos `VersionPadron` y `EntradaPadron` con versionado, soft-delete, tenant isolation, PII cifrada en email.
- `padron-import-xlsx`: Importación manual de padrón via `.xlsx`/`.csv` con vista previa (columnas, filas), confirmación, y registro de auditoría.
- `moodle-ws-client`: Cliente base para Moodle Web Services (`integrations/moodle_ws.py`) con autenticación token, mapeo de errores a `502` con reintento, y funciones core (`get_enrolled_users`, `get_users`, `get_grades`).
- `padron-moodle-sync`: Sincronización de padrón desde Moodle WS: on-demand via API y nocturna programada (worker). Fallback automático a import manual si Moodle no responde.
- `padron-api`: Endpoints REST para CRUD de padrón (listar versiones, ver entradas de una versión, activar versión), protegidos con RBAC `calificaciones:importar`.
- `materia-vaciar`: Endpoint para vaciar datos de padrón de una materia (scope RN-04: solo datos del usuario actual), con confirmación y auditoría.

### Modified Capabilities
- *(ninguna — es el primer módulo de ingesta)*

## Impact

- **Backend**: nuevos archivos en `app/models/`, `app/schemas/`, `app/repositories/`, `app/services/`, `app/api/v1/routers/`, `app/integrations/moodle_ws.py`.
- **Base de datos**: migración Alembic con tablas `version_padron` y `entrada_padron`.
- **Dependencias nuevas**: `openpyxl` (lectura `.xlsx`), `httpx` (cliente HTTP async para Moodle WS).
- **Worker**: se agrega slot para tarea programada de sync nocturna (el worker ya existe, se extiende su lógica).
- **Configuración**: nuevas variables de entorno por tenant (`MOODLE_WS_URL`, `MOODLE_WS_TOKEN`) ya previstas en `docs/ARQUITECTURA.md`.
