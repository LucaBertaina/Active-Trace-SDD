## ADDED Requirements

### Requirement: Crear convocatoria de evaluación

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` crear una convocatoria de evaluación (Evaluacion). La convocatoria SHALL definir: materia_id, cohorte_id, tipo (Parcial | TP | Coloquio | Recuperatorio), instancia (denominación libre, ej: "Coloquio Final"), dias_disponibles (ventana de inscripción en días). Junto con la convocatoria, el usuario SHALL poder definir una lista de turnos, cada uno con fecha_hora y cupo_maximo. El sistema SHALL crear la Evaluacion y todos los TurnoEvaluacion asociados en una misma transacción.

#### Scenario: Creación exitosa de convocatoria con 3 turnos
- **WHEN** un COORDINADOR crea una convocatoria con materia_id="M1", cohorte_id="C1", tipo="Coloquio", instancia="Coloquio Final", dias_disponibles=10, y turnos=[{fecha_hora:"2026-08-15T09:00", cupo_maximo:5}, {fecha_hora:"2026-08-15T11:00", cupo_maximo:5}, {fecha_hora:"2026-08-16T09:00", cupo_maximo:5}]
- **THEN** el sistema crea 1 Evaluacion y 3 TurnoEvaluacion con los datos provistos

#### Scenario: Rechazo de convocatoria sin turnos
- **WHEN** un COORDINADOR crea una convocatoria sin turnos
- **THEN** el sistema rechaza la operación con error 422

#### Scenario: Rechazo sin permiso estructura:gestionar
- **WHEN** un ALUMNO intenta crear una convocatoria
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Listar convocatorias

El sistema SHALL permitir listar convocatorias de evaluación con métricas operativas. Cada convocatoria en el listado SHALL incluir: id, materia, instancia, tipo, días_disponibles, cantidad de convocados (de PadronColoquio), cantidad de reservas activas y cantidad de cupos libres totales.

#### Scenario: Listado de convocatorias con métricas
- **WHEN** un COORDINADOR consulta el listado de convocatorias
- **THEN** el sistema retorna las convocatorias activas con métricas de convocados, reservas y cupos libres

### Requirement: Obtener convocatoria por ID con detalle

El sistema SHALL permitir obtener una convocatoria individual incluyendo su lista de turnos con estado de ocupación.

#### Scenario: Consulta de convocatoria con turnos
- **WHEN** un COORDINADOR consulta una convocatoria con id="E1"
- **THEN** el sistema retorna la Evaluacion con un array `turnos` donde cada turno incluye fecha_hora, cupo_maximo, cupos_ocupados (derivado de reservas activas)

### Requirement: Auditoría de creación de convocatoria

El sistema SHALL registrar en AuditLog la creación de cada convocatoria con código `COLOQUIO_CONVOCATORIA_CREAR`, incluyendo en `detalle` la cantidad de turnos generados.

#### Scenario: Registro de auditoría al crear convocatoria
- **WHEN** un COORDINADOR crea una convocatoria con 3 turnos
- **THEN** el sistema crea un AuditLog con accion="COLOQUIO_CONVOCATORIA_CREAR" y detalle conteniendo {"turnos_generados": 3}
