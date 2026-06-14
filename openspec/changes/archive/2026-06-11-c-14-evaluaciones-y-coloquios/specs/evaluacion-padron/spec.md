## ADDED Requirements

### Requirement: Importar alumnos a una convocatoria

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` importar una lista de alumnos habilitados para una convocatoria específica. El usuario SHALL enviar un array de `alumno_ids` (UUIDs de Usuario con rol ALUMNO). El sistema SHALL crear registros en `PadronColoquio` para cada alumno, ignorando duplicados (si el alumno ya está convocado, no se genera error).

#### Scenario: Importación exitosa de alumnos
- **WHEN** un COORDINADOR envía ["A1", "A2", "A3"] a POST /api/coloquios/{evaluacion_id}/convocados
- **THEN** el sistema crea 3 registros en PadronColoquio asociados a la evaluación

#### Scenario: Importación ignora alumnos ya convocados
- **WHEN** un COORDINADOR envía ["A1", "A2"] donde "A1" ya estaba convocado
- **THEN** el sistema crea 1 nuevo registro (para "A2") y retorna éxito sin error por duplicado

#### Scenario: Rechazo de alumno_id inexistente
- **WHEN** un COORDINADOR envía un alumno_id que no corresponde a ningún Usuario
- **THEN** el sistema rechaza la operación con error 422

#### Scenario: Rechazo sin permiso estructura:gestionar
- **WHEN** un ALUMNO intenta importar alumnos a una convocatoria
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Listar alumnos convocados

El sistema SHALL permitir listar los alumnos convocados a una evaluación específica.

#### Scenario: Listado de convocados
- **WHEN** un COORDINADOR consulta los convocados de la evaluación "E1"
- **THEN** el sistema retorna la lista de alumnos (id, nombre, apellidos) que tienen registro en PadronColoquio para esa evaluación

### Requirement: Eliminar alumno de una convocatoria

El sistema SHALL permitir eliminar (soft-delete) un alumno del padrón de una convocatoria.

#### Scenario: Eliminación exitosa de convocado
- **WHEN** un COORDINADOR elimina un convocado de la evaluación "E1"
- **THEN** el sistema setea `deleted_at` en el registro de PadronColoquio correspondiente
