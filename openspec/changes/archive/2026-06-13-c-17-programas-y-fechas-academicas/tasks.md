## 1. Audit constant + Model

- [x] 1.1 Agregar constante `AUDIT_PROGRAMA_MATERIA_CREAR = "PROGRAMA_MATERIA_CREAR"` en `app/services/audit_service.py`
- [x] 1.2 Exportar `AUDIT_PROGRAMA_MATERIA_CREAR` en `app/services/__init__.py`
- [x] 1.3 Crear modelo ORM `ProgramaMateria` en `app/models/programa_materia.py` con campos: `id` (UUID PK), `tenant_id`, `materia_id` (FK→materia.id, RESTRICT), `carrera_id` (FK→carrera.id, RESTRICT), `cohorte_id` (FK→cohorte.id, RESTRICT), `titulo` (String 200), `referencia_archivo` (String 500, nullable), `cargado_at` (DateTime, server_default=now()). Hereda `TimeStampedMixin` + `TenantScopedMixin`
- [x] 1.4 Exportar `ProgramaMateria` en `app/models/__init__.py`

## 2. Repository

- [x] 2.1 Crear `ProgramaMateriaRepository` en `app/repositories/programa_materia_repository.py` heredando `BaseRepository[ProgramaMateria]`
- [x] 2.2 Implementar método `get_many_filtered()` con filtros por `materia_id`, `carrera_id`, `cohorte_id`, ordenado por `cargado_at` descendente

## 3. Schemas Pydantic

- [x] 3.1 Crear `app/schemas/programa_materia.py` con schemas:
  - `ProgramaMateriaCreate` (materia_id, carrera_id, cohorte_id, titulo, referencia_archivo opcional) con `extra='forbid'`
  - `ProgramaMateriaResponse` (todos los campos + created_at, deleted_at) con `from_attributes=True`

## 4. Service

- [x] 4.1 Crear `ProgramaMateriaService` en `app/services/programa_materia_service.py` con:
  - `crear(data, actor_id)`: crea entidad + registra audit con `AUDIT_PROGRAMA_MATERIA_CREAR`; retorna 201
  - `listar(materia_id, carrera_id, cohorte_id, limit, offset)`: delega al repo, retorna lista
  - `obtener(programa_id)`: busca por ID, 404 si no existe
  - `eliminar(programa_id)`: soft-delete, 404 si no existe

## 5. Router

- [x] 5.1 Crear `app/api/v1/routers/programas.py` con router `programas_router` y endpoints:
  - `POST /programas` → crear_programa (guard: `estructura:gestionar`)
  - `GET /programas` → listar_programas (filtros: materia_id, carrera_id, cohorte_id query params)
  - `GET /programas/{id}` → obtener_programa
  - `DELETE /programas/{id}` → eliminar_programa (guard: `estructura:gestionar`), 204
- [x] 5.2 Registrar `programas_router` en `app/api/v1/routers/__init__.py`
- [x] 5.3 Incluir `programas_router` con prefix `/api/v1` en `app/main.py`

## 6. Migración Alembic

- [x] 6.1 Generar migración Alembic para crear tabla `programa_materia` con columnas, FKs (RESTRICT), e índices (tenant_id, materia_id, carrera_id, cohorte_id)

## 7. Tests

- [x] 7.1 Test de modelo: instanciar `ProgramaMateria` con atributos mínimos, verificar UUID auto-generado y valores default
- [x] 7.2 Test de repository: CRUD con tenant scope, filtros, soft-delete, aislamiento multi-tenant
- [x] 7.3 Test de service: crear con audit, listar con filtros, obtener 404, eliminar soft-delete 404
- [x] 7.4 Test de router: creación 201 con `estructura:gestionar`, 403 sin permiso, listado, obtención, soft-delete 204, 404 en inexistente
- [x] 7.5 Verificar cobertura ≥80% líneas
