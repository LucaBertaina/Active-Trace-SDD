## Why

C-10 ya nos trajo las calificaciones y el umbral de aprobación. Pero sin análisis, esos datos son solo números. El docente necesita identificar rápidamente alumnos en riesgo (atrasados), entender el rendimiento de su comisión (ranking, reportes rápidos) y gestionar correcciones pendientes (TPs sin corregir). La coordinación y administración requieren vistas transversales para monitorear el estado académico del tenant. Este change entrega todo eso: del dato crudo a la decisión informada.

## What Changes

- **Nuevo permiso `atrasados:ver`** asignado a TUTOR, PROFESOR, COORDINADOR, ADMIN, NEXO.
- **Nuevo router `/api/v1/analisis`** con todos los endpoints de análisis, reportes y monitores, guardados con `atrasados:ver`.
- **Cómputo de alumnos atrasados** (F2.2, RN-06): cruza `EntradaPadron` con `Calificacion` para detectar actividades faltantes y/o notas bajo umbral. Sin modelo nuevo — todo se computa en service-layer.
- **Ranking de actividades aprobadas** (F2.3, RN-09): query agregada `GROUP BY entrada_padron_id` con `HAVING COUNT(aprobada) > 0`.
- **Reportes rápidos por materia** (F2.4): métricas consolidadas: total alumnos, actividades detectadas, tasa de aprobación, atrasados count.
- **Notas finales agrupadas** (F2.5): agrega actividades por alumno y computa nota final consolidada.
- **Exportar TPs sin corregir** (F2.6, RN-07/RN-08): cruza reporte de finalización con calificaciones, solo actividades textuales. Descargable `.xlsx`.
- **Monitor general** (F2.7): vista transversal de todos los alumnos del tenant. Filtros: materia, regional, comisión, búsqueda por alumno, estado de actividad.
- **Monitor de seguimiento tutor/profesor** (F2.8): igual al general pero filtrado a alumnos asignados al usuario. Sin filtro "regional".
- **Monitor de seguimiento coordinación/admin** (F2.9): extiende F2.8 con filtro de rango de fechas.
- **Auditoría**: todas las consultas de análisis registran `ANALISIS_CONSULTAR` en el audit log.

## Capabilities

### New Capabilities

- `atrasados-computo`: Cómputo de alumnos atrasados por materia (RN-06). Cruza `EntradaPadron` vs `Calificacion` para detectar actividades faltantes y notas bajo umbral.
- `ranking-aprobadas`: Ranking de alumnos por cantidad de actividades aprobadas (RN-09). Solo incluye alumnos con ≥1 aprobada.
- `reportes-rapidos`: Métricas consolidadas por materia: total alumnos, actividades, aprobación rate, atrasados.
- `notas-finales-agrupadas`: Agregación de actividades por alumno con nota final computada.
- `exportar-sin-corregir`: Exportación `.xlsx` de TPs textuales finalizados sin calificación (RN-07/RN-08).
- `monitor-general`: Vista transversal de todos los alumnos del tenant con filtros (materia, regional, comisión, búsqueda, estado).
- `monitor-seguimiento`: Vista de alumnos asignados al usuario con filtros (materia, comisión, actividad, mínimo cumplido). F2.8 y F2.9.
- `permiso-atrasados-ver`: Nuevo permiso `atrasados:ver` en el catálogo de RBAC.

### Modified Capabilities

- *(ninguna — es el primer módulo de análisis)*

## Impact

- **Backend**: nuevo router `app/api/v1/routers/analisis.py`, nuevo service `app/services/analisis_service.py`, nuevos schemas en `app/schemas/analisis.py`. Sin nuevos modelos ORM — todo sobre Calificacion, UmbralMateria, EntradaPadron, Asignacion existentes.
- **Base de datos**: sin migraciones — no se crean tablas nuevas.
- **Permisos**: agregar `atrasados:ver` al seed de permisos del tenant y asignarlo a TUTOR, PROFESOR, COORDINADOR, ADMIN, NEXO.
- **Auditoría**: nuevo código de acción `ANALISIS_CONSULTAR` en el catálogo de audit log (constante en C-05).
- **Dependencias nuevas**: `openpyxl` ya existente de C-08/C-09, reutilizable para export `.xlsx`.
