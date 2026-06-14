## ADDED Requirements

### Requirement: ALUMNO ve convocatorias disponibles

El sistema SHALL permitir a un ALUMNO autenticado (con permiso `evaluaciones:reservar`) ver las convocatorias activas para las que está convocado (tiene registro en PadronColoquio). El listado SHALL mostrar solo las convocatorias donde el alumno está en el padrón y que tengan al menos un turno con cupo disponible.

#### Scenario: ALUMNO ve convocatorias disponibles
- **WHEN** un ALUMNO autenticado consulta GET /api/coloquios/disponibles
- **THEN** el sistema retorna las convocatorias donde el alumno está en PadronColoquio y tiene turnos con cupos disponibles

### Requirement: ALUMNO reserva turno

El sistema SHALL permitir a un ALUMNO autenticado (permiso `evaluaciones:reservar`) reservar un turno específico en una convocatoria para la que está habilitado. La reserva SHALL verificar: (1) el alumno está en PadronColoquio de la evaluación, (2) el turno tiene cupo disponible (reservas activas < cupo_maximo), (3) el alumno no tiene otra reserva activa en la misma evaluación. La verificación de cupo SHALL hacerse con bloqueo pesimista (`SELECT ... FOR UPDATE`) para evitar race conditions.

#### Scenario: Reserva exitosa con cupo disponible
- **WHEN** un ALUMNO con id="A1" reserva el turno "T1" de la convocatoria "E1" donde está convocado y con cupo disponible
- **THEN** el sistema crea una ReservaEvaluacion con estado "Activa"

#### Scenario: Rechazo de reserva sin cupo
- **WHEN** un ALUMNO intenta reservar un turno donde cupos_ocupados >= cupo_maximo
- **THEN** el sistema rechaza la operación con error 409 (Conflict)

#### Scenario: Rechazo de doble reserva en misma evaluación
- **WHEN** un ALUMNO ya tiene una reserva activa en la evaluación "E1" e intenta reservar otro turno de la misma evaluación
- **THEN** el sistema rechaza la operación con error 409

#### Scenario: Rechazo de reserva por alumno no convocado
- **WHEN** un ALUMNO que NO está en PadronColoquio de "E1" intenta reservar un turno
- **THEN** el sistema rechaza la operación con error 403

### Requirement: ALUMNO cancela reserva

El sistema SHALL permitir a un ALUMNO cancelar su propia reserva activa. La reserva SHALL cambiar su estado a "Cancelada". Una reserva cancelada NO SHALL contar para el cupo ocupado del turno.

#### Scenario: Cancelación exitosa
- **WHEN** un ALUMNO cancela su reserva activa con id="R1"
- **THEN** el sistema cambia el estado de la reserva a "Cancelada"

#### Scenario: Rechazo de cancelación de reserva de otro alumno
- **WHEN** un ALUMNO intenta cancelar una reserva que pertenece a otro alumno
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Auditoría de reserva y cancelación

El sistema SHALL registrar en AuditLog las acciones de reserva (`COLOQUIO_RESERVA_CREAR`) y cancelación (`COLOQUIO_RESERVA_CANCELAR`).

#### Scenario: Auditoría al crear reserva
- **WHEN** un ALUMNO reserva un turno exitosamente
- **THEN** el sistema crea un AuditLog con accion="COLOQUIO_RESERVA_CREAR"

#### Scenario: Auditoría al cancelar reserva
- **WHEN** un ALUMNO cancela su reserva
- **THEN** el sistema crea un AuditLog con accion="COLOQUIO_RESERVA_CANCELAR"

### Requirement: Unique constraint (turno_id, alumno_id)

El sistema SHALL tener una constraint de unicidad en la combinación `(turno_id, alumno_id)` en la tabla `reserva_evaluacion` para prevenir doble reserva al mismo turno a nivel BD.

#### Scenario: Unique constraint evita doble reserva en BD
- **WHEN** se intenta insertar una segunda ReservaEvaluacion con el mismo turno_id y alumno_id que una existente (no cancelada)
- **THEN** la BD rechaza la inserción con error de unique constraint
