## MODIFIED Requirements

### Requirement: Asignacion model with FK constraints

The system SHALL create an `Asignacion` model with columns: `id` (UUID PK), `tenant_id` (UUID FK → tenant.id), `usuario_id` (UUID FK → user.id, NOT NULL), `rol_id` (UUID FK → rol.id, NOT NULL), `materia_id` (UUID FK → materia.id, nullable), `carrera_id` (UUID FK → carrera.id, nullable), `cohorte_id` (UUID FK → cohorte.id, nullable), `comisiones` (ARRAY of TEXT, default empty), `responsable_id` (UUID FK → user.id, nullable), `desde` (DATE, NOT NULL), `hasta` (DATE, nullable). Includes soft delete via `TimeStampedMixin.deleted_at`. All FK relationships SHALL use `ON DELETE RESTRICT`.

*(Sin cambios en el modelo — se mantiene igual. Los nuevos requisitos son operacionales.)*

## ADDED Requirements

### Requirement: Recuperar equipo completo por materia×carrera×cohorte

El repositorio SHALL proveer un método `get_equipo(materia_id, carrera_id, cohorte_id)` que retorna todas las asignaciones no eliminadas que comparten esa combinación dentro del tenant.

#### Scenario: Obtener equipo existente

- **WHEN** se invoca `get_equipo(materia_id, carrera_id, cohorte_id)` con valores que tienen asignaciones
- **THEN** retorna todas las asignaciones activas (no soft-deleted) con esa combinación

#### Scenario: Obtener equipo sin asignaciones

- **WHEN** se invoca `get_equipo(materia_id, carrera_id, cohorte_id)` con valores sin asignaciones
- **THEN** retorna lista vacía

### Requirement: Batch create de asignaciones

El repositorio SHALL proveer un método `batch_create(asignaciones: list[Asignacion])` que inserta múltiples asignaciones en una sola transacción.

#### Scenario: Batch create exitoso

- **WHEN** se invoca `batch_create` con una lista de 3 objetos Asignacion
- **THEN** las 3 asignaciones se persisten en una transacción y se retornan con sus IDs asignados

#### Scenario: Batch create con error de FK hace rollback

- **WHEN** se invoca `batch_create` con una lista donde uno de los `usuario_id` no existe
- **THEN** la transacción hace rollback y no se persiste ninguna asignación

### Requirement: Update masivo de vigencia de equipo

El repositorio SHALL proveer un método `update_vigencia_equipo(materia_id, carrera_id, cohorte_id, desde, hasta)` que actualiza los campos `desde` y/o `hasta` de todas las asignaciones de un equipo.

#### Scenario: Update vigencia de todo el equipo

- **WHEN** se invoca `update_vigencia_equipo` con materia_id, carrera_id, cohorte_id, desde y hasta
- **THEN** todas las asignaciones de ese equipo actualizan sus fechas

#### Scenario: Update con desde=None conserva el valor existente

- **WHEN** se invoca `update_vigencia_equipo` con `desde=None` y `hasta=<nuevo_valor>`
- **THEN** solo se actualiza `hasta`; `desde` no se modifica

### Requirement: Filter de listado por cohorte_id

El repositorio SHALL aceptar `cohorte_id` como filtro opcional en `get_many_with_filters()`.

#### Scenario: Listar asignaciones filtradas por cohorte

- **WHEN** se invoca `get_many_with_filters(cohorte_id=<uuid>)`
- **THEN** la query incluye `WHERE cohorte_id = <uuid>` y retorna solo las asignaciones de esa cohorte
