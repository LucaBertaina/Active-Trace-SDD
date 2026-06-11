## Why

Los COORDINADORES y ADMINs necesitan gestionar equipos docentes completos (no asignaciones individuales) para cada cuatrimestre: ver qué docentes están en sus equipos, asignar varios a la vez, clonar equipos entre períodos, modificar vigencias en lote y exportar la composición del equipo. Sin estas operaciones, la configuración de cada período académico requiere horas de trabajo manual asignando docente por docente.

## What Changes

### F4.2 — Vista "mis equipos" del docente
- Nuevo endpoint `GET /api/v1/equipos/mis-equipos` que devuelve las comisiones/materias donde el usuario autenticado está asignado, con rol, carrera, cohorte, vigencia
- Filtros: estado (vigente/vencida), materia, rol, carrera, cohorte
- Permiso requerido: `equipos:ver` (nuevo permiso para lectura de equipos)

### F4.3 — Gestión de asignaciones individuales
- **Ya existe** en `asignaciones.py`. No se modifica. Reutilizado.

### F4.4 — Asignación masiva
- Nuevo endpoint `POST /api/v1/equipos/asignacion-masiva`
- Recibe: lista de `usuario_id`, `materia_id`, `carrera_id`, `cohorte_id`, `rol_id`, `comisiones`, `desde`, `hasta`, `responsable_id`
- Batch insert de N asignaciones en una transacción
- Si alguna falla (ej. usuario no existe), falla toda la operación (transaccional)
- Registra audit con código `ASIGNACION_MODIFICAR`
- Permiso requerido: `equipos:asignar`

### F4.5 — Clonar equipo entre períodos
- Nuevo endpoint `POST /api/v1/equipos/clonar`
- Recibe: `origen_materia_id`, `origen_carrera_id`, `origen_cohorte_id`, `destino_materia_id`, `destino_carrera_id`, `destino_cohorte_id`, `nuevo_desde`, `nuevo_hasta`
- Duplica asignaciones vigentes del origen al destino con nuevas fechas (RN-12)
- Registra audit con código `ASIGNACION_MODIFICAR`
- Permiso requerido: `equipos:asignar`

### F4.6 — Modificar vigencia general del equipo
- Nuevo endpoint `PATCH /api/v1/equipos/{equipo_id}/vigencia`
- Recibe: `desde`, `hasta` opcionales
- Actualiza todas las asignaciones del equipo en una operación
- Un "equipo" se define como el conjunto de asignaciones que comparten `materia_id × carrera_id × cohorte_id` (más `tenant_id`)
- Registra audit con código `ASIGNACION_MODIFICAR`
- Permiso requerido: `equipos:asignar`

### F4.7 — Exportar equipo
- Nuevo endpoint `GET /api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}/exportar`
- Devuelve archivo .xlsx descargable con todas las asignaciones del equipo: docente, rol, materia, carrera, cohorte, comisiones, vigencia, estado
- Permiso requerido: `equipos:ver`

## Capabilities

### New Capabilities

- `equipo-consulta`: Vista "mis equipos" del docente autenticado con filtros (F4.2) y consulta de equipo completo por materia×carrera×cohorte
- `equipo-asignacion-masiva`: Asignación masiva de múltiples docentes a un contexto académico (F4.4)
- `equipo-clonar`: Clonación de equipo docente entre cohortes con ajuste de fechas (F4.5) — implementa RN-12
- `equipo-vigencia`: Modificación masiva de fechas de vigencia de todas las asignaciones de un equipo (F4.6)
- `equipo-exportar`: Exportación a .xlsx de la composición de un equipo docente (F4.7)

### Modified Capabilities

- `asignacion-management`: Se agregan requisitos para:
  - Filtro por `cohorte_id` en endpoint de listado
  - Operación `get_equipo(materia_id, carrera_id, cohorte_id)` para recuperar todas las asignaciones que forman un equipo
  - Operación `batch_create()` para asignación masiva

## Impact

### Backend — Nuevos archivos
- `backend/app/api/v1/routers/equipos.py` — router para endpoints de equipo (F4.2, F4.4, F4.5, F4.6, F4.7)
- `backend/app/services/equipo_service.py` — servicio con lógica de equipo: mis-equipos, asignación masiva, clonación, vigencia general, exportación
- `backend/app/schemas/equipo.py` — schemas para requests/responses de equipo (masiva, clonar, vigencia)
- `backend/app/repositories/equipo_repository.py` — queries de equipo (get_equipo, batch_create, clone_equipo, update_vigencia_equipo) — OPCIONAL: si las queries se pueden agregar al repositorio existente, se prefiere extender `AsignacionRepository`

### Backend — Archivos modificados
- `backend/app/schemas/asignacion.py` — agregar `cohorte_id` al filtro de listado
- `backend/app/repositories/asignacion_repository.py` — agregar filtro por `cohorte_id` en `get_many_with_filters()`, nuevo método `get_equipo()`, nuevo método `batch_create()`
- `backend/app/services/asignacion_service.py` — agregar método `listar_equipo(materia_id, carrera_id, cohorte_id)`
- `backend/app/api/v1/routers/__init__.py` — registrar nuevo router `equipos_router`
- `backend/app/core/permissions.py` — agregar permiso `equipos:ver`

### Permisos RBAC
- Nuevo permiso: `equipos:ver` — lectura de equipos (mis-equipos, exportar)
- `equipos:asignar` — ya existe, se reutiliza para escritura

### Auditoría
- Todas las operaciones de escritura registran audit con código `ASIGNACION_MODIFICAR`
