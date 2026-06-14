## 1. Enums y Modelos

- [x] 1.1 Agregar enums `TipoEvaluacion` (Parcial, TP, Coloquio, Recuperatorio) y `EstadoReserva` (Activa, Cancelada) a `app/models/enums.py`
- [x] 1.2 Crear modelo `Evaluacion` en `app/models/evaluacion.py` con atributos: tenant_id, materia_id, cohorte_id, tipo (TipoEvaluacion), instancia, dias_disponibles + mixins
- [x] 1.3 Crear modelo `TurnoEvaluacion` en `app/models/turno_evaluacion.py` con atributos: tenant_id, evaluacion_id, fecha_hora, cupo_maximo + mixins
- [x] 1.4 Crear modelo `ReservaEvaluacion` en `app/models/reserva_evaluacion.py` con atributos: tenant_id, turno_id, alumno_id, estado (EstadoReserva) + unique constraint (turno_id, alumno_id) + mixins
- [x] 1.5 Crear modelo `ResultadoEvaluacion` en `app/models/resultado_evaluacion.py` con atributos: tenant_id, evaluacion_id, alumno_id, nota_final + mixins
- [x] 1.6 Crear modelo `FechaAcademica` en `app/models/fecha_academica.py` con atributos: tenant_id, materia_id, cohorte_id, tipo (TipoEvaluacion), numero, periodo, fecha, titulo + mixins
- [x] 1.7 Crear modelo `PadronColoquio` en `app/models/padron_coloquio.py` con atributos: tenant_id, evaluacion_id, alumno_id + mixins
- [x] 1.8 Actualizar `app/models/__init__.py` para exportar los nuevos modelos y enums
- [x] 1.9 Generar migración Alembic con `alembic revision --autogenerate -m "011_add_evaluaciones_coloquios"` y verificar el SQL generado (revisar FKs, tipos, unique constraints)

## 2. Repositorios

- [x] 2.1 Crear `EvaluacionRepository` en `app/repositories/evaluacion_repository.py` con métodos: create, get, get_many (con filtros por materia/cohorte/tipo), count_evaluaciones_activas, soft_delete
- [x] 2.2 Crear `TurnoEvaluacionRepository` en `app/repositories/turno_evaluacion_repository.py` con métodos: create, get, get_by_evaluacion, get_with_lock (SELECT ... FOR UPDATE), bulk_create, soft_delete
- [x] 2.3 Crear `ReservaEvaluacionRepository` en `app/repositories/reserva_evaluacion_repository.py` con métodos: create, get, get_by_alumno_y_evaluacion, get_activa_by_turno_y_alumno, cancel, count_activas_by_turno, get_many_con_detalle, count_reservas_activas, get_by_turno, tenant_scope por defecto
- [x] 2.4 Crear `ResultadoEvaluacionRepository` en `app/repositories/resultado_evaluacion_repository.py` con métodos: create, upsert, get_by_evaluacion_y_alumno, get_by_evaluacion, count_resultados, soft_delete
- [x] 2.5 Crear `FechaAcademicaRepository` en `app/repositories/fecha_academica_repository.py` con métodos: create, get, get_many_filtered, update_fecha, soft_delete
- [x] 2.6 Crear `PadronColoquioRepository` en `app/repositories/padron_coloquio_repository.py` con métodos: bulk_create (ignorando duplicados), get_by_evaluacion, delete_convocado (soft-delete), exists, count_by_evaluacion, count_alumnos_activos
- [x] 2.7 Actualizar `app/repositories/__init__.py`

## 3. Schemas Pydantic

- [x] 3.1 Crear `app/schemas/coloquio.py` con todos los schemas Pydantic
- [x] 3.2 Todos los schemas con `model_config = ConfigDict(extra='forbid')` en request y `from_attributes=True` en response
- [x] 3.3 Actualizar `app/schemas/__init__.py`

## 4. Servicios

- [x] 4.1 Crear `EvaluacionService` con todos los métodos de FL-07
- [x] 4.2 Crear `FechaAcademicaService` con CRUD
- [x] 4.3 Implementar auditoría en ambos servicios usando AuditService/constant audit codes
- [x] 4.4 Actualizar `app/services/__init__.py`

## 5. Routers

- [x] 5.1 Crear router `coloquios.py` en `app/api/v1/routers/` con todos los endpoints
- [x] 5.2 Aplicar guards `require_permission()` en los endpoints correspondientes según las especificaciones
- [x] 5.3 Agregar router al `app/main.py`

## 6. Tests

- [x] 6.1 Tests de modelos y enums: creación, representación, valores válidos
- [x] 6.2 Tests de `EvaluacionRepository`: CRUD, filtros por materia/cohorte/tipo, tenant scope, soft-delete
- [x] 6.3 Tests de `TurnoEvaluacionRepository`: CRUD, get_by_evaluacion, get_with_lock, bulk_create
- [x] 6.4 Tests de `ReservaEvaluacionRepository`: CRUD, get_by_alumno_y_evaluacion, count_activas_by_turno, unique constraint (turno_id, alumno_id), cancel
- [x] 6.5 Tests de `ResultadoEvaluacionRepository`: CRUD, upsert (crear y actualizar), get_by_evaluacion
- [x] 6.6 Tests de `FechaAcademicaRepository`: CRUD, filtros, update, soft-delete
- [x] 6.7 Tests de `PadronColoquioRepository`: bulk_create, duplicados ignorados, get_by_evaluacion, delete
- [x] 6.8 Tests de `EvaluacionService`:
  - Creación de convocatoria con turnos genera Evaluacion + TurnoEvaluacion correctamente
  - Rechazo de convocatoria sin turnos (error 422)
  - Reserva exitosa con cupo disponible
  - Rechazo de reserva sin cupo (error 409)
  - Rechazo de doble reserva en misma evaluación (error 409)
  - Rechazo de reserva por alumno no convocado (error 403)
  - Cancelación de reserva propia
  - Rechazo de cancelación de reserva ajena (error 403)
  - Importación de convocados (incluyendo duplicados ignorados)
  - Listado disponible para ALUMNO (solo convocatorias donde está convocado y con cupo)
  - Registro batch de resultados con upsert
  - Rechazo de resultado para alumno sin reserva (error 422)
  - Métricas consolidadas correctas
  - Agenda con filtros (materia, rango fechas)
  - Auditoría registrada en cada acción significativa
- [x] 6.9 Tests de `FechaAcademicaService`: CRUD, filtros, auditoría en creación
- [x] 6.10 Tests de integración de endpoints (HTTPX): permisos, validaciones, flujos felices, 403, 404, 409, 422
