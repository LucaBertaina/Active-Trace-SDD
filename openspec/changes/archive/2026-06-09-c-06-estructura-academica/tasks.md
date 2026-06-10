## 1. Foundation — Model Enum and Migration 004

- [x] 1.1 Create `app/models/enums.py` with shared `EstadoEntidad(str, enum.Enum)` — values `ACTIVA` and `INACTIVA`
- [x] 1.2 **RED**: Write test `test_migration_004_applies_and_rolls_back` — verify migration round-trip (up then down)
- [x] 1.3 **GREEN**: Create Alembic migration `004_create_carrera_cohorte_materia.py` — create ENUM type `estado_entidad`, tables `carrera`, `cohorte`, `materia` with all columns, PKs, FKs, and unique constraints
- [x] 1.4 **TRIANGULATE**: Run `alembic upgrade head` then `alembic downgrade -1` then `alembic upgrade head` — verify round-trip works
- [x] 1.5 Run `alembic check` — verify no unrecorded schema changes

## 2. Carrera Model (TDD)

- [x] 2.1 **RED**: Write test `test_carrera_creation` — create `Carrera` with `codigo="TUPAD"`, `nombre="Tecnicatura..."`, assert `id` is UUID, `codigo` and `nombre` match
- [x] 2.2 **GREEN**: Create `app/models/carrera.py` — `Carrera(Base, TimeStampedMixin, TenantScopedMixin)` with `codigo`, `nombre`, `estado`, and `UniqueConstraint("tenant_id", "codigo")`
- [x] 2.3 **TRIANGULATE**: Write tests `test_carrera_codigo_unique_per_tenant`, `test_carrera_same_codigo_different_tenant_ok` — verify uniqueness constraint isolation
- [x] 2.4 Write test `test_carrera_default_estado` — verify default estado is `ACTIVA`

## 3. Carrera Repository (TDD)

- [x] 3.1 **RED**: Write test `test_carrera_repository_create_and_get` — create a `Carrera` via repository, retrieve by `get(id)`, assert matches
- [x] 3.2 **GREEN**: Create `app/repositories/carrera_repository.py` — `CarreraRepository(BaseRepository[Carrera])` with `_model` property
- [x] 3.3 **TRIANGULATE**: Write tests `test_carrera_repository_get_all`, `test_carrera_repository_tenant_isolation` — tenant isolation verified
- [x] 3.4 Write test `test_carrera_repository_soft_delete` — verify `soft_delete()` sets `deleted_at` (inherited from BaseRepository)

## 4. Carrera Service (TDD)

- [x] 4.1 **RED**: Write test `test_carrera_service_crear` — call `CarreraService.crear()` with valid data, assert carrera returned with id
- [x] 4.2 **GREEN**: Create `app/services/carrera_service.py` — `CarreraService` with `listar()`, `obtener()`, `crear()` (with uniqueness validation), `actualizar()`, `desactivar()`
- [x] 4.3 **TRIANGULATE**: Write tests `test_carrera_service_crear_duplicate_raises`, `test_carrera_service_desactivar_sets_inactive`, `test_carrera_service_obtener_not_found`
- [x] 4.4 Write test `test_carrera_service_desactivar_con_cohortes_activas` — verify desactivar fails if carrera has active cohorts (check via CohorteService/repo)

## 5. Carrera Schemas (Pydantic)

- [x] 5.1 Create `app/schemas/estructura_academica.py` with `CarreraCreate`, `CarreraUpdate`, `CarreraResponse` — all with `model_config = ConfigDict(extra="forbid", from_attributes=True)`
- [x] 5.2 Ensure `CarreraResponse` includes `id`, `codigo`, `nombre`, `estado`, `created_at`, `updated_at`
- [x] 5.3 Write test `test_carrera_schema_rejects_extra_fields` — verify `extra='forbid'` works

## 6. Cohorte Model (TDD)

- [x] 6.1 **RED**: Write test `test_cohorte_creation` — create `Cohorte` with valid `carrera_id`, `nombre`, `anio`, `vig_desde`, assert persisted correctly
- [x] 6.2 **GREEN**: Create `app/models/cohorte.py` — `Cohorte(Base, TimeStampedMixin, TenantScopedMixin)` with `carrera_id` FK, `nombre`, `anio`, `vig_desde`, `vig_hasta` nullable, `estado`, and `UniqueConstraint("tenant_id", "carrera_id", "nombre")`
- [x] 6.3 **TRIANGULATE**: Write tests `test_cohorte_nombre_unique_per_carrera`, `test_cohorte_same_nombre_different_carrera_ok`, `test_cohorte_vig_hasta_nullable`
- [x] 6.4 Write test `test_cohorte_requires_carrera_fk` — verify FK constraint on `carrera_id`

## 7. Cohorte Repository (TDD)

- [x] 7.1 **RED**: Write test `test_cohorte_repository_create_and_get_by_carrera` — create cohorte, retrieve via `get_by_carrera()`
- [x] 7.2 **GREEN**: Create `app/repositories/cohorte_repository.py` — `CohorteRepository(BaseRepository[Cohorte])` with `get_by_carrera(carrera_id)` method
- [x] 7.3 **TRIANGULATE**: Write test `test_cohorte_repository_tenant_isolation` — tenant isolation verified

## 8. Cohorte Service (TDD)

- [x] 8.1 **RED**: Write test `test_cohorte_service_crear_con_carrera_activa` — create cohorte for an active carrera, assert success
- [x] 8.2 **GREEN**: Create `app/services/cohorte_service.py` — `CohorteService` with `listar(carrera_id)`, `obtener()`, `crear()` (validates carrera exists and is active), `actualizar()`, `desactivar()`
- [x] 8.3 **TRIANGULATE**: Write test `test_cohorte_service_crear_con_carrera_inactiva_raises` — create cohorte for inactive carrera, assert ValueError
- [x] 8.4 Write test `test_cohorte_service_desactivar` — desactivar cohorte sets estado INACTIVA

## 9. Cohorte Schemas

- [x] 9.1 Add `CohorteCreate`, `CohorteUpdate`, `CohorteResponse` to `app/schemas/estructura_academica.py` — `extra='forbid'`, `from_attributes=True`
- [x] 9.2 Write test `test_cohorte_schema_rejects_extra_fields`

## 10. Materia Model (TDD)

- [x] 10.1 **RED**: Write test `test_materia_creation` — create `Materia` with `codigo="PROG_I"`, `nombre="Programación I"`, assert persisted
- [x] 10.2 **GREEN**: Create `app/models/materia.py` — `Materia(Base, TimeStampedMixin, TenantScopedMixin)` with `codigo`, `nombre`, `estado`, and `UniqueConstraint("tenant_id", "codigo")`
- [x] 10.3 **TRIANGULATE**: Write tests `test_materia_codigo_unique_per_tenant`, `test_materia_same_codigo_different_tenant_ok`

## 11. Materia Repository (TDD)

- [x] 11.1 **RED**: Write test `test_materia_repository_find_by_codigo` — create materia, retrieve via `find_by_codigo()`
- [x] 11.2 **GREEN**: Create `app/repositories/materia_repository.py` — `MateriaRepository(BaseRepository[Materia])` with `find_by_codigo(codigo)` method
- [x] 11.3 **TRIANGULATE**: Write test `test_materia_repository_tenant_isolation` — materia from tenant B not visible in tenant A

## 12. Materia Service (TDD)

- [x] 12.1 **RED**: Write test `test_materia_service_crear` — create materia via service
- [x] 12.2 **GREEN**: Create `app/services/materia_service.py` — `MateriaService` with `listar()`, `obtener()`, `crear()`, `actualizar()`, `desactivar()`
- [x] 12.3 **TRIANGULATE**: Write test `test_materia_service_crear_duplicate_raises` — duplicate codigo raises ValueError

## 13. Materia Schemas

- [x] 13.1 Add `MateriaCreate`, `MateriaUpdate`, `MateriaResponse` to `app/schemas/estructura_academica.py`
- [x] 13.2 Write test `test_materia_schema_rejects_extra_fields`

## 14. Router — Estructura Académica Endpoints

- [x] 14.1 **RED**: Write integration test `test_carrera_endpoints_require_permission` — verify all carrera endpoints return 403 without `estructura:gestionar` permission
- [x] 14.2 **GREEN**: Create `app/api/v1/routers/estructura_academica.py` — router with prefix `/admin`, tags `["estructura-academica"]`, all endpoints guarded with `require_permission("estructura:gestionar")`
- [x] 14.3 Implement `GET /admin/carreras`, `POST /admin/carreras`, `GET /admin/carreras/{id}`, `PATCH /admin/carreras/{id}`, `DELETE /admin/carreras/{id}` — delegate to `CarreraService`
- [x] 14.4 Implement `GET /admin/cohortes` (with optional `carrera_id` filter), `POST /admin/cohortes`, `GET /admin/cohortes/{id}`, `PATCH /admin/cohortes/{id}`, `DELETE /admin/cohortes/{id}` — delegate to `CohorteService`
- [x] 14.5 Implement `GET /admin/materias`, `POST /admin/materias`, `GET /admin/materias/{id}`, `PATCH /admin/materias/{id}`, `DELETE /admin/materias/{id}` — delegate to `MateriaService`
- [x] 14.6 **TRIANGULATE**: Write integration tests `test_crear_carrera_api`, `test_obtener_carrera_api`, `test_actualizar_carrera_api`, `test_desactivar_carrera_api` — full CRUD via HTTP
- [x] 14.7 Write integration tests for cohortes: `test_crear_cohorte_api`, `test_crear_cohorte_carrera_inactiva_409`
- [x] 14.8 Write integration tests for materias: `test_crear_materia_api`, `test_crear_materia_duplicate_409`

## 15. Wiring — Register Everything

- [x] 15.1 Update `app/models/__init__.py` — export `Carrera`, `Cohorte`, `Materia`, `EstadoEntidad`
- [x] 15.2 Update `app/repositories/__init__.py` — export `CarreraRepository`, `CohorteRepository`, `MateriaRepository`
- [x] 15.3 Update `app/services/__init__.py` — export `CarreraService`, `CohorteService`, `MateriaService`
- [x] 15.4 Update `app/main.py` — register `estructura_academica` router with prefix `/api/v1`

## 16. Final Verification

- [x] 16.1 Run full test suite `pytest tests/ -v` — **313 passed, 1 skipped** ✅
- [x] 16.2 Run `alembic check` — no unrecorded schema changes ✅
- [x] 16.3 Run `alembic history` — migration 004 is present and current ✅
- [x] 16.4 Run `coverage run -m pytest tests/` and `coverage report` — verify coverage meets thresholds (≥80% lines, ≥90% business rules)
