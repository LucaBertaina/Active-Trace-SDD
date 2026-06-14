## ADDED Requirements

### Requirement: Registrar guardia

El sistema SHALL permitir a un usuario con permiso `guardias:registrar` crear un registro de guardia. La guardia SHALL contener: asignacion_id (quién cubre), materia_id, carrera_id, cohorte_id, día de la semana, horario (rango textual, ej: "14:00–14:45"), estado inicial "Pendiente" y comentarios opcionales. El sistema SHALL auto-asignar `creada_at` con la fecha-hora actual.

#### Scenario: Registro exitoso de guardia por TUTOR
- **WHEN** un TUTOR registra una guardia con materia_id="M1", carrera_id="C1", cohorte_id="CH1", dia="Lunes", horario="14:00–14:45"
- **THEN** el sistema crea una Guardia con estado="Pendiente" y creada_at igual a la fecha-hora actual

#### Scenario: Rechazo sin permiso guardias:registrar
- **WHEN** un ALUMNO intenta registrar una guardia
- **THEN** el sistema rechaza con error 403

#### Scenario: Rechazo con FK inválida
- **WHEN** un TUTOR intenta registrar una guardia con materia_id="inexistente"
- **THEN** el sistema rechaza con error 422

### Requirement: Cambiar estado de guardia

El sistema SHALL permitir cambiar el estado de una guardia entre "Pendiente", "Realizada" y "Cancelada". Solo el creador de la guardia o un COORDINADOR/ADMIN SHALL poder cambiar el estado.

#### Scenario: TUTOR marca su propia guardia como Realizada
- **WHEN** el TUTOR que registró la guardia cambia el estado a "Realizada"
- **THEN** la guardia tiene estado="Realizada"

#### Scenario: COORDINADOR cancela una guardia de otro tutor
- **WHEN** un COORDINADOR cambia el estado de una guardia ajena a "Cancelada"
- **THEN** la guardia tiene estado="Cancelada"

#### Scenario: TUTOR no puede modificar guardia de otro tutor
- **WHEN** un TUTOR intenta modificar el estado de una guardia registrada por otro TUTOR
- **THEN** el sistema retorna 404 (la guardia no es visible para él)

### Requirement: Listar guardias (vista propia)

El sistema SHALL permitir a un TUTOR o PROFESOR listar sus propias guardias, filtradas por materia, estado y rango de fechas de creada_at.

#### Scenario: TUTOR consulta sus guardias del mes
- **WHEN** un TUTOR consulta guardias con filtro de creada_at entre "2026-08-01" y "2026-08-31"
- **THEN** el sistema retorna solo las guardias de ese TUTOR en ese rango

### Requirement: Listar guardias (vista global)

El sistema SHALL permitir a COORDINADOR y ADMIN listar todas las guardias del tenant, con filtros por materia, tutor (asignacion_id), carrera, cohorte, día, estado y rango de fechas.

#### Scenario: COORDINADOR consulta todas las guardias de una materia
- **WHEN** un COORDINADOR consulta guardias con materia_id="M1"
- **THEN** el sistema retorna todas las guardias de esa materia de todos los tutores del tenant

### Requirement: Auditoría de registro de guardia

El sistema SHALL registrar en AuditLog cada creación de guardia.

#### Scenario: Registro de auditoría al crear guardia
- **WHEN** un TUTOR registra una guardia
- **THEN** el sistema crea un AuditLog con accion="GUARDIA_CREAR" y detalle conteniendo {"materia_id": "...", "dia": "Lunes"}
