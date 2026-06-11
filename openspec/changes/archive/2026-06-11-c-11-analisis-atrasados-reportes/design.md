## Context

activia-trace ya cuenta con calificaciones importadas (C-10) y el modelo `Calificacion` con `aprobado()` computado en base a `UmbralMateria`. Existen los modelos `EntradaPadron` (alumnos), `Asignacion` (docentes ↔ materias), y el RBAC con permisos finos. El permiso `atrasados:ver` aún no está creado.

Este change construye toda la capa de análisis sobre los datos existentes, **sin nuevos modelos ni migraciones**. Todo el cómputo de atrasados, ranking, reportes y monitores se realiza en service-layer mediante consultas SQLAlchemy sobre las tablas existentes.

El proyecto ya tiene implementados C-01 a C-10: foundation, tenancy, auth, RBAC, audit-log, estructura académica, usuarios/asignaciones, equipos docentes, padrón y calificaciones/umbral.

---

## Goals / Non-Goals

**Goals:**

- Cómputo de alumnos atrasados por materia (F2.2, RN-06): cruza `EntradaPadron` activa con `Calificacion` para detectar actividades faltantes y notas bajo umbral.
- Ranking de actividades aprobadas (F2.3, RN-09): solo alumnos con ≥1 actividad aprobada, orden descendente.
- Reportes rápidos por materia (F2.4): métricas consolidadas (total alumnos, actividades, aprobación rate, atrasados).
- Notas finales agrupadas (F2.5): agrega actividades por alumno y computa nota final.
- Exportar TPs sin corregir (F2.6, RN-07/RN-08): cruza finalización con calificaciones, solo textuales, descargable `.xlsx`.
- Monitor general (F2.7): vista transversal de todos los alumnos del tenant con filtros (materia, regional, comisión, búsqueda, estado).
- Monitor de seguimiento tutor/profesor (F2.8): alumnos asignados al usuario, mismos filtros sin "regional".
- Monitor de seguimiento coordinación/admin (F2.9): F2.8 + rango de fechas.
- Nuevo permiso `atrasados:ver` asignado a TUTOR, PROFESOR, COORDINADOR, ADMIN, NEXO.
- Auditoría con código `ANALISIS_CONSULTAR`.

**Non-Goals:**

- Frontend de análisis y monitores (→ C-22, C-23).
- Sincronización de calificaciones desde Moodle WS (ya existe en C-09 como esqueleto).
- Modificaciones al modelo de datos (Calificacion, UmbralMateria, EntradaPadron).
- Histórico de análisis o snapshots de atrasados (todo es tiempo real contra la DB).
- Export en formatos distintos a `.xlsx`.

---

## Decisions

### D1 — `atrasado` como cómputo en service-layer, no campo almacenado

| Alternativa | Veredicto |
|-------------|-----------|
| **Cómputo en service** — se evalúa en cada consulta cruzando `EntradaPadron` con `Calificacion` y `UmbralMateria` | ✅ **Elegido** |
| Vista materializada en DB — tabla `alumno_atrasado` actualizada por trigger/task | Descartado: complejidad innecesaria, los datos cambian poco (solo con nuevas importaciones) y las consultas son livianas para volúmenes de una materia (~30 alumnos × ~20 actividades). |

**Implementación**: `AnalisisService.listar_atrasados(materia_id, ...)` hace:
1. Obtener `EntradaPadron` activa para la materia+cohorte.
2. Obtener todas las `Calificacion` para esa materia+cohorte.
3. Obtener `UmbralMateria` para la asignación del docente (o default).
4. Para cada alumno: identificar actividades con calificación y aplicar `Calificacion.aprobado()`. Si alguna actividad esperada no tiene calificación → atrasado. Si tiene calificación no aprobada → atrasado.

### D2 — Ranking: query agregada con GROUP BY y HAVING

```
SELECT entrada_padron_id, COUNT(*) as aprobadas
FROM calificacion
WHERE materia_id = :materia_id
  AND aprobado_por_umbral(:umbral, :valores) = true
GROUP BY entrada_padron_id
HAVING COUNT(*) > 0  -- RN-09
ORDER BY aprobadas DESC
```

`aprobado_por_umbral` no es SQL nativo — se implementa en Python post-query o mediante una expresión SQLAlchemy `case()` que evalúa numérica vs textual. Dado que el volumen es bajo (~600 registros por materia), es aceptable traer todas las calificaciones y computar en Python.

### D3 — Monitores: un solo service con parámetros de scope

| Monitor | Scope de alumnos | Filtros adicionales |
|---------|------------------|---------------------|
| F2.7 — General | Todos los `EntradaPadron` del tenant para las materias filtradas | regional, materia, comisión, búsqueda, estado |
| F2.8 — Tutor/Profesor | Solo alumnos vinculados a materias donde el usuario tiene asignación activa | materia, comisión, búsqueda, estado (sin regional) |
| F2.9 — Coordinación/Admin | Solo alumnos vinculados a materias donde el usuario tiene asignación activa | F2.8 + rango de fechas |

`AnalisisService.monitorear(scope, filtros)` recibe un enum de scope y un objeto `FiltrosMonitor` con todos los filtros opcionales. El repository arma la query dinámicamente según qué filtros están presentes.

### D4 — Export .xlsx con openpyxl in-memory

Mismo patrón que C-08 (export equipo docente):
1. Service genera el workbook en memoria con `BytesIO`.
2. Router devuelve `StreamingResponse` con `media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"`.
3. Nombre de archivo: `tps_sin_corregir_{materia}_{timestamp}.xlsx`.

### D5 — Nuevo permiso `atrasados:ver`

Se agrega al catálogo de permisos del tenant (seed de RBAC). Asignado a:

| Rol | `atrasados:ver` |
|-----|:----------------:|
| TUTOR | ✅ |
| PROFESOR | ✅ |
| COORDINADOR | ✅ |
| ADMIN | ✅ |
| NEXO | ✅ |
| FINANZAS | ❌ |
| ALUMNO | ❌ |

### D6 — Auditoría con `ANALISIS_CONSULTAR`

Cada endpoint del router `/api/v1/analisis` registra un evento de auditoría `ANALISIS_CONSULTAR` con:
- `materia_id` si aplica
- `detalle`: JSON con filtros aplicados
- `filas_afectadas`: count de resultados retornados

La constante `AUDIT_ANALISIS_CONSULTAR` se agrega al catálogo de C-05.

### D7 — Estructura del router

```
GET    /api/v1/analisis/atrasados           → listar_atrasados (F2.2)
GET    /api/v1/analisis/ranking             → ranking_aprobadas (F2.3)
GET    /api/v1/analisis/reportes            → reportes_rapidos (F2.4)
GET    /api/v1/analisis/notas-finales       → notas_finales_agrupadas (F2.5)
GET    /api/v1/analisis/exportar-sin-corregir → exportar_sin_corregir (F2.6)
GET    /api/v1/analisis/monitor-general     → monitor_general (F2.7)
GET    /api/v1/analisis/monitor-seguimiento → monitor_seguimiento (F2.8, F2.9)
```

Todos con guard `require_permission("atrasados:ver")`.

### D8 — Cómputo de aprobado en análisis

Para el análisis, se reutiliza el método `Calificacion.aprobado(umbral, valores_aprobatorios)` del modelo. El service obtiene el `UmbralMateria` correspondiente a la asignación del docente que importó las calificaciones, o usa defaults si no existe. Esto asegura consistencia con el criterio definido en C-10.

---

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Volumen alto en monitor general** — si el tenant tiene muchos alumnos (ej: 5000+), traer todos los `EntradaPadron` sin paginación puede ser pesado | Paginación obligatoria (limit/offset) en endpoints de monitores. Límite default 50, máximo 200. |
| **Atrasado computado vs almacenado** — cada consulta recalcula, lo que podría ser lento si se consulta muy seguido | Los datos de calificaciones cambian pocas veces al día (solo con importaciones). Caching con TTL corto (5 min) es opcional y se difiere. |
| **Export .xlsx con muchas filas** — un monitor con cientos de alumnos puede generar archivos grandes | Streaming con `StreamingResponse` y escritura en buffer. Límite práctico de 10000 filas. |
| **Umbral no configurado** — si ningún docente configuró umbral, se usan defaults | El service de umbral ya devuelve defaults si no existe `UmbralMateria` (implementado en C-10). |
| **Match de actividades entre calificaciones y finalización** — el nombre de la actividad puede diferir entre ambos reportes | Se normaliza (trim, lower) al cruzar. Si no hay match, se salta con warning. |

---

## Migration Plan

1. **Seed de permisos**: agregar `atrasados:ver` al script de seed de RBAC (archivo existente de C-04).
2. **Constante de auditoría**: agregar `AUDIT_ANALISIS_CONSULTAR = "ANALISIS_CONSULTAR"` al módulo de constantes de auditoría (C-05).
3. **Deploy**: nuevo código solamente — sin migraciones de DB.
4. **Rollback**: revertir el commit. Los permisos se limpian con `DELETE FROM role_permissions WHERE permission = 'atrasados:ver'`.

---

## Open Questions

- **OQ-01**: En F2.8/F2.9, la definición de "alumnos asignados al usuario" — ¿se refiere a alumnos de materias donde el usuario tiene asignación activa como TUTOR/PROFESOR? Por ahora: sí. Se filtran `EntradaPadron` cuya materia tiene una `Asignacion` activa para el usuario.
- **OQ-02**: En el monitor general (F2.7), el filtro "regional" viene del campo `regional` de `EntradaPadron` o del `Usuario`? Por ahora: `EntradaPadron.regional` (desnormalizado en el padrón).
- **OQ-03**: ¿El export de TPs sin corregir requiere cruzar con el reporte de finalización subido (C-10), o se puede detectar directamente desde Calificacion (actividades textuales sin nota = sin corregir)? Por ahora: necesita el reporte de finalización (RN-07 explícitamente cruza finalización del LMS con calificaciones). Se asume que el usuario ya subió el reporte.
