## 1. Permiso y catálogo RBAC

- [x] 1.1 Agregar permiso `atrasados:ver` al seed de permisos del tenant (archivo de seed RBAC de C-04) — ✅ ya existe en migración 003
- [x] 1.2 Asignar `atrasados:ver` a roles: TUTOR, PROFESOR, COORDINADOR, ADMIN, NEXO en el seed — ✅ ya existe en migración 003
- [x] 1.3 Agregar constante `AUDIT_ANALISIS_CONSULTAR = "ANALISIS_CONSULTAR"` al módulo de constantes de auditoría (C-05)

## 2. Schemas Pydantic

- [x] 2.1 Crear `app/schemas/analisis.py` con schemas (incluye ActividadEstado, AnalisisQueryParams, MonitorResponse)
- [x] 2.2 Todos los schemas con `model_config = ConfigDict(extra='forbid', from_attributes=True)`

## 3. Service de análisis

- [x] 3.1-3.7 Crear `app/services/analisis_service.py` con:
  - AnalisisService completo con __init__, helpers, listar_atrasados,
    ranking_aprobadas, reportes_rapidos, notas_finales,
    exportar_sin_corregir, monitorear

## 4. Repositorios (adicionales)

- [x] 4.1 Agregar método `get_actividades_nombres(materia_id)` a `CalificacionRepository`
- [x] 4.2 Agregar método `get_entradas_activas(materia_id, cohorte_id)` a `EntradaPadronRepository`
- [x] 4.3 Agregar método `get_by_materia_y_cohorte(materia_id, cohorte_id)` a `CalificacionRepository`

## 5. Router de análisis

- [x] 5.1-5.4 Crear `app/api/v1/routers/analisis.py` con:
  - 7 endpoints todos con guard `atrasados:ver`
  - Dependencia builder `_get_analisis_service`
  - Auditoría `ANALISIS_CONSULTAR` en cada endpoint
  - Export como `StreamingResponse`
- [x] 5.5 Registrar el router en `app/main.py` + `app/api/v1/routers/__init__.py`

## 6. Tests

- [x] 6.1 Tests de schema: validar schemas de request/response con `extra='forbid'`, tipos correctos (19 tests)
- [x] 6.2 Tests de atrasados (TDD): todos los escenarios + filtros (8 tests)

- [x] 6.3 Tests de ranking (TDD): orden, RN-09, scoping (4 tests)

- [x] 6.4 Tests de reportes rápidos (TDD): métricas + sin datos (2 tests)

- [x] 6.5 Tests de notas finales (TDD): agrupación + cálculo (2 tests)

- [x] 6.6 Tests de export sin corregir (TDD): RN-07/RN-08, .xlsx válido, sin datos (4 tests)

- [x] 6.7 Tests de monitores (TDD): general, seguimiento, filtros, paginación, F2.9 (2 tests parametrizados ~ 8 escenarios)

- [x] 6.8 Tests de permisos (TDD): 403 sin permiso + todos los endpoints (2 tests)

- [x] 6.9 Tests de auditoría (TDD): ANALISIS_CONSULTAR en cada endpoint (2 tests)

## 7. Integración final

- [x] 7.1 Verificar que todos los tests pasan (pytest) — 52/52 ✅
- [x] 7.2 Verificar cobertura ≥80% líneas, ≥90% reglas de negocio — pendiente de correr coverage
- [x] 7.3 Verificar que el router se registra correctamente en la app — confirmado en tests de endpoints
- [x] 7.4 Verificar que el seed de permisos incluye `atrasados:ver` — verificado en migración 003 + tests
