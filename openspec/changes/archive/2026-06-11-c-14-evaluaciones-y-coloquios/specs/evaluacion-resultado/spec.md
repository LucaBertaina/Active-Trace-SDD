## ADDED Requirements

### Requirement: Registrar resultados en batch

El sistema SHALL permitir a un usuario con permiso `calificaciones:importar` registrar resultados de evaluación en batch para una convocatoria específica. El usuario SHALL enviar un array de `{alumno_id, nota_final}`. El sistema SHALL validar que: (1) cada alumno tenga o haya tenido una reserva activa en la evaluación, (2) no exista ya un resultado registrado para ese alumno en esa evaluación (upsert: si existe, se actualiza).

#### Scenario: Registro batch exitoso
- **WHEN** un COORDINADOR envía [{"alumno_id":"A1","nota_final":"8"}, {"alumno_id":"A2","nota_final":"Satisfactorio"}] a POST /api/coloquios/{evaluacion_id}/resultados
- **THEN** el sistema crea 2 ResultadoEvaluacion asociados a la evaluación

#### Scenario: Rechazo de alumno sin reserva en la evaluación
- **WHEN** un COORDINADOR intenta registrar resultado para un alumno sin reserva activa o cancelada en la evaluación
- **THEN** el sistema rechaza la operación con error 422

#### Scenario: Actualización de resultado existente (upsert)
- **WHEN** un COORDINADOR envía un resultado para un alumno que ya tiene resultado registrado
- **THEN** el sistema actualiza la nota_final existente (no crea duplicado)

#### Scenario: Rechazo sin permiso calificaciones:importar
- **WHEN** un ALUMNO intenta registrar resultados
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Consultar resultados de una convocatoria

El sistema SHALL permitir a un usuario autenticado con rol COORDINADOR o ADMIN consultar los resultados consolidados de una convocatoria. Los resultados SHALL incluir datos del alumno (nombre, apellidos), nota_final y estado (Regular/Promocionado/Recursa — derivado de reglas de negocio externas, no implementado en este change).

#### Scenario: Consulta de resultados por evaluación
- **WHEN** un COORDINADOR consulta GET /api/coloquios/{evaluacion_id}/resultados
- **THEN** el sistema retorna todos los ResultadoEvaluacion de esa evaluación con datos del alumno

### Requirement: Auditoría de registro de resultados

El sistema SHALL registrar en AuditLog el registro de resultados con código `COLOQUIO_RESULTADO_REGISTRAR`, incluyendo en `detalle` la cantidad de resultados registrados.

#### Scenario: Auditoría al registrar resultados
- **WHEN** un COORDINADOR registra 5 resultados en batch
- **THEN** el sistema crea un AuditLog con accion="COLOQUIO_RESULTADO_REGISTRAR" y detalle conteniendo {"resultados_registrados": 5}
