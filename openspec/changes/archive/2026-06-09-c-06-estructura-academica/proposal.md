## Why

Hasta ahora el sistema tiene autenticación, RBAC y el modelo de tenant, pero **no tiene ningún concepto de estructura académica**: no existen carreras, cohortes ni materias. Sin estas entidades raíz del dominio, no se pueden construir los módulos centrales del producto: importación de calificaciones, análisis de atrasados, comunicación, equipos docentes, encuentros, coloquios ni liquidaciones.

Este change construye los **cimientos académicos** del sistema: Carrera (programa académico), Cohorte (camada de estudiantes) y Materia (catálogo de materias por tenant). Con estas tres entidades, los changes subsiguientes (C-07 usuarios y asignaciones, C-09 padrón, C-10 calificaciones, etc.) pueden empezar a operar sobre datos académicos reales.

## What Changes

- **Modelo Carrera**: nueva entidad ORM `Carrera` con `codigo` (único por tenant), `nombre`, `estado` (Activa/Inactiva), hereda `TimeStampedMixin` + `TenantScopedMixin`.
- **Modelo Cohorte**: nueva entidad ORM `Cohorte` vinculada a una `Carrera`, con `nombre` (único por tenant+carrera), `anio`, `vig_desde`, `vig_hasta` (nullable), `estado` (Activa/Inactiva).
- **Modelo Materia**: nueva entidad ORM `Materia` con `codigo` (único por tenant), `nombre`, `estado` (Activa/Inactiva). Catálogo único por tenant (ADR-006).
- **Repositorios concretos**: `CarreraRepository`, `CohorteRepository`, `MateriaRepository` heredando de `BaseRepository` con tenant scope.
- **Servicios CRUD**: `CarreraService`, `CohorteService`, `MateriaService` con lógica de validación (unicidad, transiciones de estado, regla carrera inactiva → no cohortes activas).
- **ABM endpoints**: `GET/POST /api/v1/admin/carreras`, `GET/PATCH/DELETE /api/v1/admin/carreras/{id}`, e igual patrón para `cohortes` y `materias`, todos con guard `estructura:gestionar` (ADMIN).
- **Migración 004**: creación de tablas `carrera`, `cohorte`, `materia`.
- **Schemas Pydantic**: request/response DTOs con `extra='forbid'` para cada entidad.
- **Tests**: CRUD por entidad, unicidad por tenant, aislamiento multi-tenant, transiciones de estado activa/inactiva, regla de carrera inactiva bloqueando cohortes activas.

## Capabilities

### New Capabilities
- `carrera-model`: entidad Carrera ORM con repositorio, servicio y endpoints CRUD. Unicidad `(tenant_id, codigo)`, soft delete vía estado Inactiva.
- `cohorte-model`: entidad Cohorte ORM con repositorio, servicio y endpoints CRUD. Unicidad `(tenant_id, carrera_id, nombre)`, regla de carrera inactiva no permite cohortes activas.
- `materia-model`: entidad Materia ORM con repositorio, servicio y endpoints CRUD. Catálogo único por tenant con unicidad `(tenant_id, codigo)`.
- `migration-004-carrera-cohorte-materia`: migración Alembic 004 que crea las tablas `carrera`, `cohorte`, `materia`.

### Modified Capabilities
- *(Ninguna — C-06 es el primer change de estructura académica)*

## Impact

- **Backend**: se agregan archivos en `app/models/` (carrera.py, cohorte.py, materia.py), `app/repositories/` (carrera_repository.py, cohorte_repository.py, materia_repository.py), `app/services/` (carrera_service.py, cohorte_service.py, materia_service.py), `app/schemas/` (estructura_academica.py), `app/api/v1/routers/` (estructura_academica.py).
- **Base de datos**: migración Alembic 004 — crea tablas `carrera`, `cohorte`, `materia`.
- **main.py**: registro del nuevo router `estructura_academica` con prefix `/api/v1/admin`.
- **Tests**: nueva suite en `tests/` para modelos, repositorios, servicios y endpoints de estructura académica.
- **API**: nuevo namespace `/api/v1/admin/*` con endpoints CRUD protegidos por `estructura:gestionar` (rol ADMIN únicamente).
