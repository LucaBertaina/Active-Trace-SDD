## ADDED Requirements

### Requirement: Crear slot recurrente

El sistema SHALL permitir a un usuario con permiso `encuentros:gestionar` crear un slot de encuentro recurrente. El slot SHALL definir: materia, asignacion_id (asociación docente), título, hora, día de la semana, fecha de inicio y cantidad de semanas. El sistema SHALL generar automáticamente una `InstanciaEncuentro` por cada semana desde `fecha_inicio` hasta `fecha_inicio + cant_semanas - 1` semanas. El sistema SHALL validar que `fecha_inicio` no sea anterior a la fecha actual. El sistema SHALL rechazar `cant_semanas > 52`.

#### Scenario: Creación exitosa de slot recurrente con 4 instancias
- **WHEN** un PROFESOR crea un slot recurrente con dia_semana="Lunes", hora="18:00", fecha_inicio="2026-08-03", cant_semanas=4
- **THEN** el sistema crea 1 SlotEncuentro y 4 InstanciaEncuentro con fechas 2026-08-03, 2026-08-10, 2026-08-17, 2026-08-24 y estado "Programado"

#### Scenario: Rechazo de cant_semanas mayor a 52
- **WHEN** un PROFESOR crea un slot recurrente con cant_semanas=60
- **THEN** el sistema rechaza la operación con error 422

#### Scenario: Rechazo de fecha_inicio en el pasado
- **WHEN** un PROFESOR crea un slot recurrente con fecha_inicio anterior a la fecha actual
- **THEN** el sistema rechaza la operación con error 422

#### Scenario: Rechazo sin permiso encuentros:gestionar
- **WHEN** un ALUMNO intenta crear un slot recurrente
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Crear slot único

El sistema SHALL permitir crear un slot de encuentro único (sin recurrencia). El slot SHALL definir: materia, asignacion_id, título, hora, fecha_unica. dia_semana SHALL ser null, cant_semanas SHALL ser 0. El sistema SHALL generar exactamente 1 `InstanciaEncuentro` con la fecha y hora especificadas.

#### Scenario: Creación exitosa de encuentro único
- **WHEN** un PROFESOR crea un slot con fecha_unica="2026-08-15", hora="10:00", cant_semanas=0, dia_semana=null
- **THEN** el sistema crea 1 SlotEncuentro y 1 InstanciaEncuentro con fecha=2026-08-15, hora="10:00"

### Requirement: Listar slots por materia

El sistema SHALL permitir listar slots de encuentro filtrados por materia_id, con paginación. Los slots soft-deleteados NO SHALL aparecer.

#### Scenario: Listado de slots con filtro por materia
- **WHEN** un COORDINADOR consulta slots con materia_id="X"
- **THEN** el sistema retorna solo los slots de esa materia, excluyendo soft-deleteados

### Requirement: Obtener slot con sus instancias

El sistema SHALL permitir obtener un slot de encuentro por ID, incluyendo la lista de todas sus instancias asociadas.

#### Scenario: Consulta de slot con instancias
- **WHEN** un PROFESOR consulta un slot existente con id="S1"
- **THEN** el sistema retorna el slot con un array `instancias` conteniendo todas las InstanciaEncuentro asociadas

### Requirement: Soft-delete de slot

El sistema SHALL permitir soft-deletear un slot de encuentro. Las instancias asociadas NO SHALL ser eliminadas (su slot_id SHALL permanecer como referencia histórica).

#### Scenario: Soft-delete de slot preserva instancias
- **WHEN** un COORDINADOR soft-deletea un slot con id="S1" que tiene 3 instancias
- **THEN** el slot tiene deleted_at seteado, las 3 instancias permanecen con slot_id="S1"

### Requirement: Auditoría de creación de slot

El sistema SHALL registrar en AuditLog la creación de cada slot, incluyendo en `detalle` la cantidad de instancias generadas.

#### Scenario: Registro de auditoría al crear slot recurrente
- **WHEN** un PROFESOR crea un slot recurrente con cant_semanas=4
- **THEN** el sistema crea un AuditLog con accion="ENCUENTRO_SLOT_CREAR" y detalle conteniendo {"cant_semanas": 4, "instancias_generadas": 4}
