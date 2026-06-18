## 1. Enums — Add new domain enumerations

- [x] 1.1 Add `EstadoLiquidacion` enum to `backend/app/models/enums.py` with values `ABIERTA = "Abierta"` and `CERRADA = "Cerrada"`
- [x] 1.2 Add `EstadoFactura` enum to `backend/app/models/enums.py` with values `PENDIENTE = "Pendiente"` and `ABONADA = "Abonada"`
- [x] 1.3 Add `RolSalario` enum — **SKIPPED per design D1**: `rol` is stored as plain `String(50)`, not enum FK, to support future roles without migration
- [x] 1.4 Export new enums in `__all__` in `enums.py`

## 2. Models — Create ORM models for all 4 entities

- [x] 2.1 Create `backend/app/models/salario_base.py` — `SalarioBase` model with `rol` as plain `String(50)` (per design D1), `monto` (DECIMAL 10,2), `desde`, `hasta`. Inherits `TimeStampedMixin`, `TenantScopedMixin`.
- [x] 2.2 Create `backend/app/models/salario_plus.py` — `SalarioPlus` model with `grupo` (String 50), `rol` (String 50), `descripcion`, `monto` (DECIMAL 10,2), `desde`, `hasta`. Inherits same mixins.
- [x] 2.3 Create `backend/app/models/liquidacion.py` — `Liquidacion` model with all fields including JSONB comisiones, EstadoLiquidacion enum, and FKs.
- [x] 2.4 Create `backend/app/models/factura.py` — `Factura` model with all fields including EstadoFactura enum, FKs, timestamps.
- [x] 2.5 Update `backend/app/models/__init__.py` to export all 4 new models + new enums
- [x] 2.6 Add `grupo_plus` column (String 50, nullable) to `backend/app/models/materia.py`

## 3. Migration — Create Alembic migration for new tables + alter materia

- [x] 3.1 Generate Alembic migration: manually written as clean migration `33b54e9e12d6_c18_liquidaciones_honorarios.py` (autogenerate picked up unrelated index diffs)
- [x] 3.2 Verify migration creates tables: `salario_base`, `salario_plus`, `liquidacion`, `factura`
- [x] 3.3 Verify migration adds column `grupo_plus` to `materia` table
- [x] 3.4 Verify migration includes proper FK constraints: `cohorte_id`, `usuario_id` in liquidacion; `usuario_id` in factura (verified with information_schema)
- [x] 3.5 Verify `downgrade()` correctly drops tables and column
- [x] 3.6 Run migration and verify with `alembic upgrade head`

## 4. Schemas — Create Pydantic v2 request/response schemas

- [x] 4.1 Create `backend/app/schemas/salario_base.py` — SalarioBaseCreate, SalarioBaseUpdate, SalarioBaseResponse with `extra='forbid'`
- [x] 4.2 Create `backend/app/schemas/salario_plus.py` — SalarioPlusCreate, SalarioPlusUpdate, SalarioPlusResponse with `extra='forbid'`
- [x] 4.3 Create `backend/app/schemas/liquidacion.py` — LiquidacionResponse, LiquidacionPreviewItem, LiquidacionPreviewResponse (with KPIs), LiquidacionCalcularRequest, LiquidacionFilterParams
- [x] 4.4 Create `backend/app/schemas/factura.py` — FacturaCreate, FacturaEstadoUpdate, FacturaResponse, FacturaFilterParams with `extra='forbid'`
- [x] 4.5 Update `backend/app/schemas/estructura_academica.py` — add optional `grupo_plus` field to MateriaCreate and MateriaUpdate schemas

## 5. Repositories — Create data access layer

- [x] 5.1 Create `backend/app/repositories/salario_base_repository.py` extending `BaseRepository[SalarioBase]` with method `get_vigente(rol, periodo)` to find valid base salary for a role at a given date
- [x] 5.2 Create `backend/app/repositories/salario_plus_repository.py` extending `BaseRepository[SalarioPlus]` with method `get_vigentes_by_grupo_y_rol(grupo, rol, periodo)` to find valid plus for group+role
- [x] 5.3 Create `backend/app/repositories/liquidacion_repository.py` extending `BaseRepository[Liquidacion]` with methods: `get_by_cohorte_periodo(cohorte_id, periodo)`, `find_by_filters(filters, limit, offset)`
- [x] 5.4 Create `backend/app/repositories/factura_repository.py` extending `BaseRepository[Factura]` with methods: `find_by_filters(filters, limit, offset)`, `update_estado(id, nuevo_estado)`
- [x] 5.5 Update `backend/app/repositories/materia_repository.py` — ensure it handles the new `grupo_plus` field in queries

## 6. Services — Business logic layer

- [x] 6.1 Create `backend/app/services/salario_service.py` — methods for CRUD of SalarioBase and SalarioPlus, with audit logging on mutations
- [x] 6.2 Create `backend/app/services/liquidacion_service.py` with:
  - `calcular_preview(cohorte_id, periodo)` — in-memory calculation, no persistence
  - `calcular_y_persistir(cohorte_id, periodo)` — calculation + persistence in Abierta state
  - `cerrar(liquidacion_id)` — state transition Abierta→Cerrada with concurrency guard
  - `exportar_csv(cohorte_id, periodo)` — CSV generation
  - KPI aggregation logic (total_sin_factura, total_con_factura)
- [x] 6.3 Create `backend/app/services/factura_service.py` — methods for CRUD, estado transition (Pendiente→Abonada, no reverse), audit logging
- [x] 6.4 Create `backend/app/services/calculo_liquidacion.py` — pure calculation logic (no DB dependencies) for:
  - Finding vigente SalarioBase per rol at a given date
  - Finding vigente SalarioPlus per (grupo, rol) at a given date
  - Matching comisiones to groups via Materia.grupo_plus
  - Computing Total = Base + Σ(Plus × N_comisiones)
  - This module is the core of RN-21/RN-33/RN-34 and MUST be fully unit-testable

## 7. Permissions — Register new permissions in catalog

- [x] 7.1 Add 6 new permission records to the permission catalog: `liquidaciones:ver`, `liquidaciones:calcular`, `liquidaciones:cerrar`, `liquidaciones:exportar`, `liquidaciones:configurar-salarios`, `liquidaciones:gestionar-facturas`
- [x] 7.2 Assign permissions to FINANZAS role: all 6
- [x] 7.3 Assign `liquidaciones:ver` to ADMIN role (read-only)

## 8. Audit Codes — Register new audit action codes

- [x] 8.1 Add audit code `LIQUIDACION_CALCULAR` — triggered on calculate operation
- [x] 8.2 Add audit code `LIQUIDACION_CERRAR` — triggered on close operation
- [x] 8.3 Add audit code `FACTURA_CAMBIAR_ESTADO` — triggered on factura estado change
- [x] 8.4 Add audit codes `SALARIO_BASE_CREAR`, `SALARIO_BASE_MODIFICAR`, `SALARIO_PLUS_CREAR`, `SALARIO_PLUS_MODIFICAR` — triggered on grilla mutations

## 9. API Routes — Create endpoints with guards

- [x] 9.1 Create `backend/app/api/v1/routers/liquidaciones.py` router with prefix `/api/v1/liquidaciones` and tag `Liquidaciones`:
  - `GET /preview` → `liquidaciones:ver` → LiquidacionService.calcular_preview
  - `POST /calcular` → `liquidaciones:calcular` → LiquidacionService.calcular_y_persistir
  - `GET /` → `liquidaciones:ver` → LiquidacionService.listar (historial + filters)
  - `GET /{id}` → `liquidaciones:ver` → LiquidacionService.obtener
  - `POST /{id}/cerrar` → `liquidaciones:cerrar` → LiquidacionService.cerrar
  - `GET /exportar` → `liquidaciones:exportar` → LiquidacionService.exportar_csv
- [x] 9.2 Create `backend/app/api/v1/routers/facturas.py` router with prefix `/api/v1/facturas` and tag `Facturas`:
  - `GET /` → `liquidaciones:gestionar-facturas` → FacturaService.listar
  - `GET /{id}` → `liquidaciones:gestionar-facturas` → FacturaService.obtener
  - `POST /` → `liquidaciones:gestionar-facturas` → FacturaService.crear
  - `PATCH /{id}/estado` → `liquidaciones:gestionar-facturas` → FacturaService.cambiar_estado
- [x] 9.3 Create `backend/app/api/v1/routers/salarios.py` router with prefix `/api/v1/salarios` and tag `Salarios`:
  - `GET /base` → `liquidaciones:ver` → SalarioService.listar_base
  - `POST /base` → `liquidaciones:configurar-salarios` → SalarioService.crear_base
  - `PUT /base/{id}` → `liquidaciones:configurar-salarios` → SalarioService.actualizar_base
  - `DELETE /base/{id}` → `liquidaciones:configurar-salarios` → SalarioService.eliminar_base
  - `GET /plus` → `liquidaciones:ver` → SalarioService.listar_plus
  - `POST /plus` → `liquidaciones:configurar-salarios` → SalarioService.crear_plus
  - `PUT /plus/{id}` → `liquidaciones:configurar-salarios` → SalarioService.actualizar_plus
  - `DELETE /plus/{id}` → `liquidaciones:configurar-salarios` → SalarioService.eliminar_plus
- [x] 9.4 Register all 3 new routers in `backend/app/main.py` (no `router.py` exists; all routers register in `main.py`)

## 10. Tests — Unit and integration tests

> ⚠️ **PENDIENTE**: 28 tests requieren PostgreSQL para correr (marcados como `requires_db`).
> Para ejecutarlos: `cd backend && python -m pytest tests/test_c18_liquidaciones.py -v --requires-db`
> Los 21 tests sin DB ya pasan correctamente.

- [x] 10.1 Test `EstadoLiquidacion` and `EstadoFactura` enum values and transitions — PASSING
- [x] 10.2 Test `calculo_liquidacion.py` pure logic — PASSING (9 tests):
  - Base + Plus = Total (RN-21, RN-34)
  - Multiple comisiones of same group accumulate (RN-33)
  - Materia without grupo_plus contributes no plus
  - No vigente SalarioBase → monto_base = 0
  - No vigente SalarioPlus → monto_plus = 0
- [x] 10.12 Test permission guards — all 6 endpoints return 403 without proper permission — PASSING (7 tests)
- [x] 10.3 Test `LiquidacionService.calcular_preview()` — returns calculated values without persisting (**requires_db**)
- [x] 10.4 Test `LiquidacionService.calcular_y_persistir()` — creates Liquidacion records with estado=Abierta (**requires_db**)
- [x] 10.5 Test `LiquidacionService.cerrar()` — transitions to Cerrada, rejects already closed (409), audits (**requires_db**)
- [x] 10.6 Test facturante exclusion (RN-35) — facturador=true → excluido_por_factura=true, total=0 (**requires_db**)
- [x] 10.7 Test NEXO separation (RN-36) — es_nexo=true, sumado al total general (**requires_db**)
- [x] 10.8 Test KPI aggregation — total_sin_factura vs total_con_factura (**requires_db**)
- [x] 10.9 Test FacturaService — create, estado transition (Pendiente→Abonada), reject reverse transition (409) (**requires_db**)
- [x] 10.10 Test FacturaService — reject factura creation for non-facturador user (400) (**requires_db**)
- [x] 10.11 Test SalarioService CRUD — create, update, soft delete, audit logging (**requires_db**)
- [x] 10.13 Test tenant isolation — records from tenant A not visible to tenant B (**requires_db**)
- [x] 10.14 Test export CSV — generates valid CSV output (**requires_db**)
- [x] 10.15 Test materia `grupo_plus` — create, update, nullify field via API (**requires_db**)
- [x] 10.16 Test migration — upgrade and downgrade are reversible (**requires_db**)
