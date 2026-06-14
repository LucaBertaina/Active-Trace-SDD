## Why

Los COORDINADORES y ADMINs necesitan gestionar los programas oficiales de cada materia (documentos PDF con el programa de la asignatura) asociados a una combinación específica de carrera × cohorte por período académico. Actualmente no existe un repositorio centralizado de programas de materia con trazabilidad — cada docente sube el programa donde puede, sin control de versiones ni visibilidad institucional.

Este change implementa el modelo `ProgramaMateria` (E16) como entidad de trazabilidad documental: permite subir la referencia al archivo del programa oficial, asociarlo a una materia × carrera × cohorte, y auditar cada carga. Es un prerequisito para el módulo de liquidaciones (C-18) que necesita verificar que el programa esté cargado para ciertas materias.

**Nota**: El change se llama `c-17-programas-y-fechas-academicas` pero las Fechas Académicas (FechaAcademica/E15/F5.4) ya fueron implementadas en C-14. El alcance de C-17 es únicamente **ProgramaMateria (E16/F5.3)**.

## What Changes

### F5.3 — Gestión de programas de materias
- **Modelo `ProgramaMateria`**: nueva entidad ORM con los campos definidos en E16: `tenant_id`, `materia_id` (FK→Materia), `carrera_id` (FK→Carrera), `cohorte_id` (FK→Cohorte), `titulo` (string 200), `referencia_archivo` (string 500 — referencia opaca al servicio de almacenamiento), `cargado_at` (timestamp auto-set).
- **Repository `ProgramaMateriaRepository`**: hereda de `BaseRepository[ProgramaMateria]`, tenant-scoped, con métodos `get_many_filtered()` para listar/filtrar por materia, carrera, cohorte. No tiene update_fecha-style porque ProgramaMateria es append-only (se sube el programa, no se edita — se reemplaza).
- **Service `ProgramaMateriaService`**: métodos `crear` (con audit `PROGRAMA_MATERIA_CREAR`), `listar` (con filtros), `obtener` (por ID), `eliminar` (soft delete). No hay `actualizar` porque el programa se reemplaza subiendo uno nuevo (append-only), siguiendo el principio de trazabilidad documental.
- **Schemas Pydantic**: `ProgramaMateriaCreate`, `ProgramaMateriaResponse` con `extra='forbid'`.
- **Router `/api/v1/programas`**: endpoints CRUD protegidos con `estructura:gestionar`:
  - `POST /api/v1/programas` → crear programa de materia
  - `GET /api/v1/programas` → listar programas (filtros: materia_id, carrera_id, cohorte_id)
  - `GET /api/v1/programas/{id}` → obtener programa por ID
  - `DELETE /api/v1/programas/{id}` → soft-delete
- **Migración Alembic**: nueva migración que crea la tabla `programa_materia` con FKs a `materia`, `carrera`, `cohorte`.
- **Auditoría**: creación registra audit con código `PROGRAMA_MATERIA_CREAR` (nueva constante en `audit_service.py`).
- **Permisos**: se reutiliza `estructura:gestionar` (ya existe, usado por FechaAcademica y estructura académica). No se requiere nuevo permiso.

## Capabilities

### New Capabilities

- `programa-materia`: entidad ProgramaMateria (E16) con modelo, repositorio tenant-scoped, servicio con auditoría y router CRUD protegido por `estructura:gestionar`. Incluye migración Alembic para la tabla `programa_materia`.

### Modified Capabilities

- *(Ninguna — C-17 introduce una entidad nueva sin modificar specs existentes)*

## Impact

### Backend — Archivos nuevos
- `backend/app/models/programa_materia.py` — modelo ORM ProgramaMateria
- `backend/app/repositories/programa_materia_repository.py` — repositorio con filtros
- `backend/app/services/programa_materia_service.py` — servicio con crear/listar/obtener/eliminar + audit
- `backend/app/schemas/programa_materia.py` — schemas Pydantic (Create, Response)
- `backend/app/api/v1/routers/programas.py` — router con endpoints CRUD
- Migración Alembic — tabla `programa_materia` con FKs

### Backend — Archivos modificados
- `backend/app/services/audit_service.py` — agregar constante `AUDIT_PROGRAMA_MATERIA_CREAR = "PROGRAMA_MATERIA_CREAR"`
- `backend/app/services/__init__.py` — exportar nueva constante de auditoría
- `backend/app/api/v1/routers/__init__.py` — registrar `programas_router`
- `backend/app/main.py` — incluir `programas_router` con prefix `/api/v1`
- `backend/app/models/__init__.py` — exportar `ProgramaMateria`

### Base de datos
- Nueva migración: creación de tabla `programa_materia` con columnas `id`, `tenant_id`, `materia_id`, `carrera_id`, `cohorte_id`, `titulo`, `referencia_archivo`, `cargado_at`, más `created_at`, `updated_at`, `deleted_at` de los mixins.
- FKs: `materia.id`, `carrera.id`, `cohorte.id` (con ondelete=RESTRICT).
- Soft delete vía `deleted_at`.

### Tests
- Tests de modelo, repositorio, servicio, endpoints de ProgramaMateria
- Casos: CRUD exitoso, filtros por materia/carrera/cohorte, 403 sin permiso, 404 si no existe, soft-delete, auditoría al crear, aislamiento multi-tenant

### Auditoría
- Nueva constante `AUDIT_PROGRAMA_MATERIA_CREAR = "PROGRAMA_MATERIA_CREAR"`
