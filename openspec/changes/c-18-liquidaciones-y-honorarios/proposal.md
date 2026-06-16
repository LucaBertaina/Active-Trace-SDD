## Why

El sistema necesita un módulo de liquidaciones y honorarios para que el equipo de FINANZAS pueda calcular, cerrar y auditar los pagos a docentes de forma automatizada. Actualmente no existe trazabilidad sobre los montos adeudados, los plus por materia, ni las facturas de docentes monotributistas. Sin este módulo, la plataforma no puede operar como sistema de gestión integral multi-tenant para instituciones educativas.

## What Changes

- **Nuevos modelos**: `SalarioBase`, `SalarioPlus`, `Liquidacion`, `Factura` con sus respectivos esquemas Pydantic, repositorios, servicios y endpoints REST.
- **Nuevo permiso `liquidaciones:*`** con acciones finas: `ver`, `calcular`, `cerrar`, `exportar`, `configurar-salarios`, `gestionar-facturas`.
- **Extensión del modelo `Materia`**: se agrega columna `grupo_plus` (texto, nullable) para mapear materia → grupo de plus salarial (resuelve PA-22).
- **Cálculo automático de liquidación mensual por (cohorte × mes)**: base por rol vigente + plus acumulable por comisión × grupo de materia (resuelve PA-23).
- **Ciclo de vida de liquidación**: abierta (editable) → cerrada (inmutable).
- **Gestión de facturas** para docentes facturantes: ABM con estados Pendiente → Abonada.
- **Segmentación contable**: liquidación general (Base+Plus), NEXO (separado pero suma al total), facturantes (excluidos del total, visibles informativamente).
- **KPIs de cabecera**: "Total sin factura" y "Total con factura".
- **Códigos de auditoría**: `LIQUIDACION_CERRAR`, `LIQUIDACION_CALCULAR`, `FACTURA_CAMBIAR_ESTADO`, `SALARIO_BASE_CREAR`, `SALARIO_PLUS_CREAR`, `SALARIO_BASE_MODIFICAR`, `SALARIO_PLUS_MODIFICAR`.

## Capabilities

### New Capabilities
- `liquidacion-vista`: Vista de liquidaciones del período con cálculo Base+Plus+Total por docente.
- `liquidacion-calculo`: Cálculo automático de liquidación mensual por (cohorte × mes) aplicando RN-21, RN-33, RN-34.
- `liquidacion-cierre`: Cierre de liquidación que inmutabiliza el registro (RN-22).
- `liquidacion-historial`: Consulta de liquidaciones cerradas de períodos anteriores.
- `grilla-salarial-abm`: ABM de SalarioBase (por rol, vigencia) y SalarioPlus (grupo × rol, vigencia) — RN-31, RN-32, RN-33.
- `facturas-gestion`: Gestión de facturas de docentes facturantes (ABM, cambio de estado Pendiente→Abonada).
- `liquidacion-exportar`: Exportación de la liquidación del período.

### Modified Capabilities
- `materia-grupo-plus`: Se agrega columna `grupo_plus` a Materia para mapear materia → grupo de plus salarial (PA-22 resuelta).

## Impact

- **Modelos nuevos**: `backend/app/models/salario_base.py`, `salario_plus.py`, `liquidacion.py`, `factura.py` + enums en `enums.py`.
- **Modelo modificado**: `backend/app/models/materia.py` — nuevo campo `grupo_plus`.
- **Migración Alembic**: una migración que crea 4 tablas + alter table a `materia`.
- **Nuevos repositorios**: 4 repos en `backend/app/repositories/`.
- **Nuevos schemas Pydantic**: 4 schemas request/response en `backend/app/schemas/`.
- **Nuevos servicios**: `liquidacion_service.py`, `factura_service.py`, `salario_service.py` en `backend/app/services/`.
- **Nuevos endpoints**: `/api/v1/liquidaciones/*` y `/api/v1/facturas/*` con guards `liquidaciones:*`.
- **Nuevos permisos**: 6 permisos `liquidaciones:*` en el catálogo.
- **Tests**: cobertura ≥80% líneas, ≥90% reglas de negocio.
- **Auditoría**: 7 nuevos códigos de acción en AuditLog.
