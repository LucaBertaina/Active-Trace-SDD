## ADDED Requirements

### Requirement: Agenda consolidada de reservas activas

El sistema SHALL permitir a usuarios con rol COORDINADOR o ADMIN consultar todas las reservas activas del tenant en una vista consolidada. El listado SHALL incluir: datos del alumno (nombre, apellidos), materia, instancia de evaluación, fecha_hora del turno reservado, y estado de la reserva. El endpoint SHALL soportar filtros opcionales: materia_id, rango de fechas (desde, hasta), estado de reserva.

#### Scenario: Consulta de agenda sin filtros
- **WHEN** un COORDINADOR consulta GET /api/coloquios/agenda
- **THEN** el sistema retorna todas las reservas activas del tenant con datos de alumno, materia, evaluación y turno

#### Scenario: Consulta de agenda filtrada por materia
- **WHEN** un COORDINADOR consulta agenda con materia_id="M1"
- **THEN** el sistema retorna solo las reservas de convocatorias de esa materia

#### Scenario: Consulta de agenda filtrada por rango de fechas
- **WHEN** un COORDINADOR consulta agenda con desde="2026-08-01" y hasta="2026-08-31"
- **THEN** el sistema retorna solo las reservas cuyos turnos están en ese rango de fechas

### Requirement: Acceso a agenda

El endpoint de agenda SHALL ser accesible para usuarios con rol COORDINADOR o ADMIN.

#### Scenario: Acceso denegado a ALUMNO
- **WHEN** un ALUMNO intenta consultar la agenda consolidada
- **THEN** el sistema rechaza la operación con error 403
