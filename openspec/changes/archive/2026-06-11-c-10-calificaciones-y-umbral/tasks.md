## 1. Modelos ORM

- [ ] 1.1 Crear `app/models/calificacion.py` con `Calificacion` (id, tenant_id, entrada_padron_id, materia_id, actividad, nota_numerica nullable, nota_textual nullable, aprobado como property, origen enum, importado_at, cargado_por, soft-delete mixins + CHECK constraint nota_numerica/textual mutuamente excluyentes)
- [ ] 1.2 Crear `app/models/umbral_materia.py` con `UmbralMateria` (id, tenant_id, asignacion_id, materia_id denormalizado, umbral_pct default 60, valores_aprobatorios JSONB, configurado_por, soft-delete mixins, unique (tenant_id, asignacion_id))
- [ ] 1.3 Agregar relaciones y export en `app/models/__init__.py`

## 2. Migración Alembic

- [ ] 2.1 Generar migración con tablas `calificacion` y `umbral_materia` (incluir índices: tenant_id, materia_id+entrada_padron_id, asignacion_id, CHECK constraint para nota_numerica/textual)
- [ ] 2.2 Verificar `alembic upgrade head` y `alembic downgrade -1`

## 3. Schemas Pydantic

- [ ] 3.1 Crear `app/schemas/calificacion.py` con schemas: `CalificacionOut` (con `aprobado` computado), `CalificacionCreate` (manual), `CalificacionList`, `ImportPreviewRequest`, `ImportPreviewResponse`, `ImportConfirmRequest`, `ImportConfirmResponse`, `ImportSummary`
- [ ] 3.2 Crear `app/schemas/umbral.py` con schemas: `UmbralMateriaOut`, `UmbralMateriaCreate`, `UmbralMateriaUpdate`, `UmbralMateriaDefault`
- [ ] 3.3 Todos los schemas con `model_config = ConfigDict(extra='forbid', from_attributes=True)`

## 4. Repositorios

- [ ] 4.1 Crear `app/repositories/calificacion_repository.py` con `CalificacionRepository` (CRUD base + `list_by_materia(materia_id, cohorte_id)` + `list_by_entrada(entrada_padron_id)` + `upsert(entrada_padron_id, actividad, data)` + `bulk_create(entries)` + `count_by_materia(materia_id)`)
- [ ] 4.2 Crear `app/repositories/umbral_materia_repository.py` con `UmbralMateriaRepository` (CRUD base + `get_by_asignacion(asignacion_id)` + `get_default()` para valores del sistema)
- [ ] 4.3 Registrar ambos en `app/repositories/__init__.py`

## 5. Servicios — Core

- [ ] 5.1 Implementar `CalificacionService` en `app/services/calificacion_service.py`:
  - `__init__(db, tenant_id, current_user_id)` con scoping
  - `computar_aprobado(nota_numerica, nota_textual, umbral)` — lógica RN-01/RN-02
  - `obtener_umbral(asignacion_id)` — resuelve umbral configurado o default (60%)
  - `listar_por_materia(materia_id, cohorte_id, filtros)` — con scoping
  - `crear_manual(entrada_padron_id, materia_id, actividad, nota, ...)` — con guard
  - `eliminar(calificacion_id)` — soft-delete + audit
- [ ] 5.2 Implementar `UmbralService` en `app/services/umbral_service.py`:
  - `__init__(db, tenant_id, current_user_id)` con scoping
  - `configurar(asignacion_id, umbral_pct, valores_aprobatorios)` — create/update + audit
  - `obtener(asignacion_id)` — con fallback a default
  - `eliminar(umbral_id)` — soft-delete + audit
- [ ] 5.3 Implementar `CalificacionImportService` en `app/services/calificacion_import_service.py`:
  - `preview_import(materia_id, file)` — parsea archivo, detecta columnas numéricas (RN-01) y textuales (RN-02)
  - `confirm_import(materia_id, cohorte_id, actividades_seleccionadas, file)` — bulk insert con upsert, match por email_hash contra EntradaPadron activa, audit

## 6. Servicios — Reporte de finalización

- [ ] 6.1 Implementar en `CalificacionImportService`:
  - `preview_finalizacion(materia_id, file)` — parsea reporte de finalización, cruza con calificaciones existentes, identifica TPs textuales sin calificar (RN-07, RN-08)

## 7. Parser de archivos LMS

- [ ] 7.1 Implementar `CalificacionFileParser` en `app/services/calificacion_file_parser.py`:
  - `detect_actividades(file)` — identifica columnas numéricas (sufijo `(Real)`) vs textuales
  - `parse_rows(file, columnas_seleccionadas)` — extrae datos de filas para las columnas elegidas
  - `validate_student_columns(header)` — verifica columnas de identificación de alumnos
  - Reutiliza `openpyxl` (de C-09) y la misma lógica de normalización de columnas

## 8. Router (Endpoints API)

- [ ] 8.1 Crear `app/api/v1/routers/calificaciones.py`:
  - `POST /api/v1/calificaciones/preview` — preview import (guard: `calificaciones:importar`)
  - `POST /api/v1/calificaciones/import` — confirm import (guard: `calificaciones:importar`)
  - `POST /api/v1/calificaciones/preview-finalizacion` — preview reporte de finalización (guard: `calificaciones:importar`)
  - `GET /api/v1/calificaciones` — listar por materia/cohorte (guard: `calificaciones:importar`)
  - `GET /api/v1/calificaciones/grupo` — agrupado por alumno (guard: `calificaciones:importar`)
  - `POST /api/v1/calificaciones` — crear manual (guard: `calificaciones:importar`)
  - `DELETE /api/v1/calificaciones/{id}` — soft-delete (guard: `calificaciones:importar`)
- [ ] 8.2 Crear `app/api/v1/routers/umbrales.py`:
  - `POST /api/v1/umbrales` — crear/actualizar umbral (guard: `calificaciones:importar`)
  - `GET /api/v1/umbrales` — obtener umbral por asignación (guard: `calificaciones:importar`)
  - `DELETE /api/v1/umbrales/{id}` — eliminar umbral (guard: `calificaciones:importar`)
- [ ] 8.3 Registrar ambos routers en `app/api/v1/routers/__init__.py`

## 9. Tests

- [ ] 9.1 Tests de modelo: crear `Calificacion` numérica y textual, verificar CHECK constraint, tenant isolation, soft-delete
- [ ] 9.2 Tests de `aprobado` computado: numérica ≥ umbral → true, numérica < umbral → false, textual en valores_aprobatorios → true, textual fuera → false
- [ ] 9.3 Tests de `UmbralMateria`: crear con default 60%, crear con valores custom, unicidad por asignación, fallback a default si no existe
- [ ] 9.4 Tests de repositorio: `list_by_materia()`, `upsert()`, `bulk_create()`, `get_by_asignacion()`, scoping por tenant
- [ ] 9.5 Tests de import xlsx: preview detecta columnas numéricas (sufijo `(Real)`) y textuales, preview rechaza archivos sin columnas de actividad, confirm crea calificaciones con upsert
- [ ] 9.6 Tests de match alumno: import cruza por email_hash contra EntradaPadron activa, alumnos sin match se saltean con warning
- [ ] 9.7 Tests de reporte de finalización: detecta TPs textuales sin calificar, excluye numéricas (RN-08)
- [ ] 9.8 Tests de `CalificacionService`: scoping (PROFESOR ve solo su materia, COORDINADOR ve todas)
- [ ] 9.9 Tests de auditoría: import genera `CALIFICACIONES_IMPORTAR`, configurar umbral también
- [ ] 9.10 Tests de integración (smoke): preview + import + listar E2E
