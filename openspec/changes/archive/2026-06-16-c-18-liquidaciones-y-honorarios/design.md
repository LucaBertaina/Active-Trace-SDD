## Context

Este change implementa el módulo de Liquidaciones y Honorarios (Épica 10) para **activia-trace**. Es el change `C-18` en el roadmap, dependiente de `C-07 usuarios-y-asignaciones` (necesita Usuario, Asignacion, Cohorte). Su governance es **CRITICO** porque maneja datos financieros.

El módulo permite a FINANZAS:
1. Definir la grilla salarial (base por rol + plus por grupo de materia).
2. Calcular liquidaciones mensuales por (cohorte × mes).
3. Cerrar liquidaciones para inmutabilizarlas.
4. Gestionar facturas de docentes facturantes (monotributistas).
5. Visualizar KPIs contables segmentados.

**Estado actual**: No existe nada de liquidaciones en el código. Es todo nuevo.

**Resolución de preguntas abiertas**:
- **PA-22 (Claves de Plus)**: Se agrega columna `grupo_plus` (text, nullable) en Materia. Cada tenant define libremente sus claves vía ABM de grilla. Una materia sin `grupo_plus` no genera plus.
- **PA-23 (Acumulación)**: Sí se acumula. `Total = Base + Σ(Plus_grupo × N_comisiones_de_ese_grupo)`. Sin tope en MVP.
- **PA-24 (Facturas globales)**: Facturas son por docente, no atadas a materias. Detalle libre. Conciliación manual.

## Goals / Non-Goals

**Goals:**
- Modelar SalarioBase, SalarioPlus, Liquidacion, Factura como entidades SQLAlchemy con tenant isolation.
- Implementar cálculo automático de liquidación: `Total = Base(rol vigente) + Σ(Plus(grupo, rol) × N_comisiones)`.
- Proveer ABM de grilla salarial con vigencia temporal (desde/hasta).
- Proveer ciclo de vida de liquidación: abierta → cerrada (inmutable).
- Proveer gestión de facturas con estados Pendiente → Abonada.
- Exponer endpoints REST con permisos finos `liquidaciones:*`.
- Registrar auditoría en acciones críticas (calcular, cerrar, cambiar estado factura).
- Migración Alembic única para las 4 tablas nuevas + alter de Materia.

**Non-Goals:**
- Interfaz de usuario frontend (se implementa en C-24). Este change es **solo backend**.
- Integración con sistemas de pago reales (transferencias, cheques). La liquidación termina en un registro contable, no en una orden de pago.
- Generación de reportes PDF avanzados. Se implementa exportación CSV básica; el detalle visual va en C-24.
- Notificaciones automáticas a docentes cuando se cierra una liquidación.
- Cálculo de cargas sociales, impuestos, retenciones. Solo base + plus.
- Conciliación automática de facturas contra liquidaciones. Es manual por FINANZAS.
- Límites o topes de acumulación de plus (post-MVP si se necesita).

## Decisions

### D1 — Modelo de datos: 4 tablas separadas + alter de Materia

**Decisión**: Crear tablas independientes `salario_base`, `salario_plus`, `liquidacion`, `factura`. No usar tabla polimórfica ni JSONB para los tipos de salario.

**Rationale**: Cada entidad tiene comportamiento y reglas distintas (vigencia, cálculo, estado). Mezclarlas en una sola tabla con discriminador violaría el principio de responsabilidad única y complicaría las queries, los índices y las migraciones. Las 4 tablas son relativamente simples y planas.

**Alternativa considerada**: Una sola tabla `configuracion_salarial` con tipo (base/plus) y JSONB para atributos variables. Se descartó porque complica la validación de esquema, los constraints de unicidad (rol+vigencia) y el tipado en Pydantic/SQLAlchemy.

### D2 — `grupo_plus` en Materia como texto libre (no FK)

**Decisión**: `grupo_plus` es una columna `VARCHAR` nullable en `materia`, no una FK a una tabla de grupos.

**Rationale**: Los grupos de plus son definidos libremente por cada tenant via ABM de `SalarioPlus.grupo`. No hay un catálogo fijo de grupos. El matching entre materia y plus se hace por coincidencia de string entre `Materia.grupo_plus` y `SalarioPlus.grupo`. Esto le da flexibilidad total al tenant sin necesidad de una tabla intermedia.

**Alternativa considerada**: Tabla `GrupoPlus` con FK desde Materia y desde SalarioPlus. Se descartó para mantener la flexibilidad: si un tenant quiere renombrar un grupo, solo cambia el string en lugar de tener que migrar FKs.

### D3 — Cálculo de liquidación: servicio dedicado con lógica pura

**Decisión**: El cálculo de liquidación vive en `LiquidacionService.calcular()`, que recibe `(cohorte_id, periodo)` y devuelve registros de liquidación en estado abierta sin persistir (previa) o persistiéndolos.

**Rationale**: El cálculo necesita cruzar 5 fuentes de datos:
1. Asignaciones vigentes en el período para encontrar docentes activos.
2. SalarioBase vigente por rol del docente.
3. SalarioPlus vigente por grupo de materia de cada comisión.
4. Materia.grupo_plus para mapear materia → grupo.
5. Usuario.facturador para excluir facturantes.

Tener esta lógica en un servicio puro permite testearla sin base de datos (inyectando repositorios mock), y reusarla tanto para previsualización como para el cálculo definitivo.

### D4 — Liquidación: previsualización sin persistencia, cierre con persistencia

**Decisión**: El endpoint GET de vista previa (`GET /api/v1/liquidaciones/preview?cohorte_id=X&periodo=YYYY-MM`) calcula en memoria y devuelve resultados SIN guardar. El endpoint POST (`POST /api/v1/liquidaciones/calcular`) persiste los registros en estado `Abierta`. El endpoint POST (`POST /api/v1/liquidaciones/{id}/cerrar`) cambia estado a `Cerrada` y audita.

**Rationale**: La previsualización permite a FINANZAS verificar antes de cualquier acción irreversible. Separar preview de persistencia evita registros huérfanos y permite iterar sobre el cálculo.

### D5 — Facturas: ABM básico con cambio de estado

**Decisión**: Factura es un CRUD simple con dos endpoints clave: `POST /api/v1/facturas` (cargar factura) y `PATCH /api/v1/facturas/{id}/estado` (Pendiente↔Abonada). Búsqueda con filtros por docente, estado, período.

**Rationale**: El flujo de facturas es simple (cargar → abonar). No necesita estados intermedios ni workflow de aprobación. La complejidad está en separar conceptualmente el universo factura/no-factura en los KPIs, no en el CRUD mismo.

### D6 — Tenancy: scope en cada repositorio

**Decisión**: Todos los nuevos modelos heredan de `TenantScopedMixin` + `TimeStampedMixin`. Los repositorios extienden `BaseRepository` que filtra por `tenant_id` automáticamente.

**Rationale**: Sigue el patrón establecido en todo el proyecto. No hay excepciones para estas entidades.

### D7 — Permisos: 6 permisos finos en catálogo `liquidaciones:*`

**Decisión**: Se crean 6 permisos en el catálogo:
- `liquidaciones:ver` — FINANZAS, ADMIN
- `liquidaciones:calcular` — FINANZAS
- `liquidaciones:cerrar` — FINANZAS
- `liquidaciones:exportar` — FINANZAS
- `liquidaciones:configurar-salarios` — FINANZAS
- `liquidaciones:gestionar-facturas` — FINANZAS

**Rationale**: Sigue el patrón RBAC fino existente en C-04. ADMIN puede VER pero no calcular/cerrar (solo FINANZAS opera).

### D8 — Soft delete en Liquidacion y Factura

**Decisión**: Liquidacion y Factura heredan `TimeStampedMixin` que incluye `deleted_at`. Sin embargo, una liquidación cerrada NO puede ser soft-deleteada (se rechaza a nivel servicio). Las facturas sí pueden ser soft-deleteadas (un error de carga).

**Rationale**: Consistencia con el patrón del proyecto. La inmutabilidad de la liquidación cerrada se enforcea en el servicio, no a nivel BD. El soft delete permite recuperación ante errores para facturas mal cargadas.

### D9 — Tipos decimales para montos

**Decisión**: Todos los montos (`monto`, `total`, `monto_base`, `monto_plus`, `tamano_kb`) usan `DECIMAL(10, 2)`.

**Rationale**: Precisión financiera sin errores de redondeo de float. Suficiente para los valores esperados (ningún monto superará 10^8 ni tendrá más de 2 decimales).

### D10 — Migración única

**Decisión**: Una sola migración Alembic que crea las 4 tablas y hace ALTER TABLE a `materia` agregando `grupo_plus`.

**Rationale**: Todos los modelos nuevos son independientes entre sí (no hay FKs cruzadas entre las nuevas tablas, solo FKs a tablas existentes como user, cohorte). Una migración es suficiente y evita el overhead de múltiples archivos.

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| **R1 — Cálculo incorrecto por datos inconsistentes**: si un docente tiene asignaciones vencidas o materias sin grupo_plus, el cálculo puede dar montos erróneos. | El cálculo excluye explícitamente asignaciones vencidas. Materias sin `grupo_plus` simplemente no generan plus (documentado en RN-33). Log detallado por docente del desglose. |
| **R2 — Rendimiento en tenants grandes**: si un tenant tiene 500+ docentes con múltiples comisiones, el cálculo puede ser lento. | El cálculo se hace en lote (por cohorte × período) con queries optimizadas. Si es necesario en el futuro, se puede agregar un job asíncrono. Para MVP, es síncrono. |
| **R3 — Facturas sin archivo adjunto**: el modelo actual requiere `referencia_archivo`. Si FINANZAS quiere cargar una factura sin PDF, no puede. | `referencia_archivo` y `tamano_kb` son opcionales (nullable). La factura se puede cargar solo con detalle textual. |
| **R4 — Datos bancarios faltantes**: RN-26 requiere CBU/banco/alias para liquidar, pero el servicio no debe fallar completamente si faltan datos de algunos docentes. | El cálculo registra una advertencia por docente sin datos bancarios pero continúa. La liquidación se genera igual; FINANZAS decide cómo proceder. |
| **R5 — Concurrencia en cierre de liquidación**: dos usuarios FINANZAS podrían intentar cerrar la misma liquidación simultáneamente. | El cierre es un UPDATE de estado con verificación previa. Se usa una transacción con `SELECT ... FOR UPDATE` para evitar condiciones de carrera. |
| **R6 — Cambios en grilla salarial después de cálculos**: si se modifica un SalarioBase después de haber calculado liquidaciones abiertas, los montos calculados quedan desactualizados. | Las liquidaciones almacenan `monto_base` y `monto_plus` como valores denormalizados en el momento del cálculo. No se recalculan automáticamente. FINANZAS debe recalcular si hubo cambios. |

## Migration Plan

1. **Migración Alembic**: `0NN_c18_liquidaciones_honorarios.py` crea:
   - `salario_base` (id, tenant_id, rol, monto, desde, hasta, created_at, updated_at, deleted_at)
   - `salario_plus` (id, tenant_id, grupo, rol, descripcion, monto, desde, hasta, created_at, updated_at, deleted_at)
   - `liquidacion` (id, tenant_id, cohorte_id, periodo, usuario_id, rol, comisiones, monto_base, monto_plus, total, es_nexo, excluido_por_factura, estado, created_at, updated_at, deleted_at)
   - `factura` (id, tenant_id, usuario_id, periodo, detalle, referencia_archivo, tamano_kb, estado, cargada_at, abonada_at, created_at, updated_at, deleted_at)
   - `ALTER TABLE materia ADD COLUMN grupo_plus VARCHAR(50)`

2. **Rollback**: `downgrade()` de la migración dropea las 4 tablas y el column.

3. **Seed data**: No hay seed automático. FINANZAS configura la grilla salarial vía ABM después del deploy.

## Known Gaps

- **🐘 Tests con DB pendientes**: 28 tests de integración (tasks 10.3–10.16) requieren PostgreSQL y no se ejecutaron. Cubren: servicio de liquidación (preview, calcular, cerrar), servicio de facturas, servicio de salarios, aislación multi-tenant, export CSV, y migración. Los 21 tests sin DB pasan correctamente.

## Open Questions

- **QA-01**: ¿El permiso `liquidaciones:exportar` debería permitir exportar también el historial o solo el período activo? → Decisión: ambos, es el mismo permiso.
- **QA-02**: ¿Se necesita validar que el período (AAAA-MM) sea un mes calendario válido y no futuro? → Decisión: Sí, el período no puede ser posterior al mes actual.
- **QA-03**: ¿Los enums de estado de liquidación y factura van en `app/models/enums.py` o en cada modelo? → Decisión: Van en `enums.py` siguiendo el patrón existente, con nombres `EstadoLiquidacion` y `EstadoFactura`.
