## Why

Los docentes y coordinadores necesitan gestionar el ciclo completo de evaluaciones finales (coloquios, parciales, recuperatorios): convocar alumnos, definir turnos con cupos, permitir que los alumnos reserven su lugar, registrar resultados y calendarizar fechas académicas. Actualmente no existe un módulo dedicado — la gestión se hace fuera del sistema, sin trazabilidad, control de cupos ni vista consolidada para coordinación.

Este cambio implementa el módulo de **Evaluaciones y Coloquios** (Épica 7 + F5.4), cubriendo desde la calendarización de fechas académicas (F5.4) hasta el flujo completo de convocatoria → reserva → resultado (FL-07), con panel de métricas (F7.1), importación de convocados (F7.2), creación y listado de convocatorias (F7.3/F7.4) y administración global de resultados (F7.5).

## What Changes

- **Nuevos modelos**: `Evaluacion`, `TurnoEvaluacion`, `ReservaEvaluacion`, `ResultadoEvaluacion`, `FechaAcademica`, `PadronColoquio` y `ConvocadoColoquio` (tabla puente alumno ↔ convocatoria).
- **API REST** `/api/coloquios/*` con protección por permisos: COORDINADOR/ADMIN gestionan, ALUMNO reserva/cancela.
- **Flujo FL-07 completo**: PROFESOR importa candidatos → crea convocatoria con días y cupos → sistema crea turnos → ALUMNO reserva → COORDINADOR consulta agenda + resultados.
- **Panel de métricas**: endpoint que consolida total de alumnos, instancias activas, reservas activas y notas registradas.
- **Registro de resultados**: endpoint batch para COORDINADOR/ADMIN que registra notas finales de coloquio.
- **Calendarización académica (F5.4)**: CRUD de fechas de parciales, TPs, coloquios y recuperatorios por materia × cohorte × número de instancia.
- **Permisos**: se reutilizan permisos existentes (`estructura:gestionar` para gestión, `evaluaciones:reservar` para ALUMNO, `calificaciones:importar` para resultados).
- **Auditoría**: registro en AuditLog de acciones significativas (crear convocatoria, reservar, cancelar, registrar resultados, crear fecha académica).
- **Migración 011** en Alembic para las 6 tablas nuevas.

## Capabilities

### New Capabilities

- `fecha-academica`: CRUD de fechas académicas (parciales, TPs, coloquios, recuperatorios) por materia × cohorte × tipo × número de instancia. Guard `estructura:gestionar` para escritura, autenticado para lectura. Incluye listado tabular y endpoints para generar fragmento LMS.
- `evaluacion-convocatoria`: Creación y gestión de convocatorias de evaluación (coloquio, parcial, recuperatorio). Define materia, instancia, tipo, días disponibles y turnos con cupo máximo. Guard `estructura:gestionar` (COORDINADOR/ADMIN).
- `evaluacion-padron`: Importación de alumnos habilitados para una convocatoria específica. POST con lista de `alumno_ids`. Guard `estructura:gestionar`.
- `evaluacion-reserva`: Reserva de turno por ALUMNO habilitado en una convocatoria. El alumno ve sus convocatorias disponibles y reserva/cancela turnos. Usa permiso existente `evaluaciones:reservar`.
- `evaluacion-resultado`: Registro y consulta de notas finales de coloquio. POST batch para COORDINADOR/ADMIN, GET para consulta consolidada. Usa permiso existente `calificaciones:importar`.
- `evaluacion-metricas`: Panel de métricas consolidadas (total alumnos, instancias activas, reservas activas, notas registradas). Lectura para COORDINADOR/ADMIN.
- `evaluacion-agenda`: Vista consolidada de reservas activas para COORDINADOR/ADMIN, con filtros por materia, rango de fechas, etc.

### Modified Capabilities

*(Ninguna — este módulo es nuevo, no modifica capacidades existentes.)*

## Impact

- **Nuevos modelos** (6 tablas): `evaluacion`, `turno_evaluacion`, `reserva_evaluacion`, `resultado_evaluacion`, `fecha_academica`, `padron_coloquio` → migración Alembic 011.
- **Nuevos enums**: `TipoEvaluacion` (Parcial, TP, Coloquio, Recuperatorio), `EstadoReserva` (Activa, Cancelada) en `app/models/enums.py`.
- **Nuevos repositorios**: `evaluacion_repository.py`, `turno_evaluacion_repository.py`, `reserva_evaluacion_repository.py`, `resultado_evaluacion_repository.py`, `fecha_academica_repository.py`, `padron_coloquio_repository.py`.
- **Nuevos servicios**: `evaluacion_service.py`, `fecha_academica_service.py`.
- **Nuevos routers**: `coloquios.py` en `backend/app/api/v1/routers/`.
- **Nuevos schemas**: Pydantic v2 para request/response de cada entidad en `backend/app/schemas/`.
- **Nuevas entradas de auditoría**: `COLOQUIO_CONVOCATORIA_CREAR`, `COLOQUIO_RESERVA_CREAR`, `COLOQUIO_RESERVA_CANCELAR`, `COLOQUIO_RESULTADO_REGISTRAR`, `FECHA_ACADEMICA_CREAR`.
- **Permisos**: reutiliza `estructura:gestionar`, `evaluaciones:reservar` (ya existe), `calificaciones:importar`. No requiere nuevos permisos.
- **Dependencias**: requiere `C-07` (usuarios y asignaciones) para FKs a `Usuario` (ALUMNO) y validación de roles; requiere `C-06` (estructura académica) para FKs a `Materia` y `Cohorte`.
