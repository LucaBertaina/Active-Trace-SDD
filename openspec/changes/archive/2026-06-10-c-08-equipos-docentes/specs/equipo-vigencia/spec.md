## ADDED Requirements

### Requirement: Modificación de vigencia general del equipo

El sistema SHALL proveer un endpoint `PATCH /api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}/vigencia` que actualiza las fechas `desde` y/o `hasta` de **todas** las asignaciones de un equipo en una sola operación.

#### Scenario: Modificar desde y hasta de todo el equipo

- **WHEN** un COORDINADOR envía PATCH `/api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}/vigencia` con:
  ```json
  {
    "desde": "2026-04-01",
    "hasta": "2026-09-30"
  }
  ```
- **THEN** el sistema actualiza el campo `desde` a `2026-04-01` y `hasta` a `2026-09-30` en todas las asignaciones del equipo, y retorna 200 con la cantidad de asignaciones afectadas

#### Scenario: Modificar solo desde (hasta se conserva)

- **WHEN** se envía PATCH con solo `"desde": "2026-03-15"` (sin `hasta`)
- **THEN** el sistema actualiza solo `desde` en todas las asignaciones; `hasta` conserva su valor anterior

#### Scenario: Modificar solo hasta (desde se conserva)

- **WHEN** se envía PATCH con solo `"hasta": "2026-10-15"` (sin `desde`)
- **THEN** el sistema actualiza solo `hasta` en todas las asignaciones; `desde` conserva su valor anterior

#### Scenario: Equipo sin asignaciones retorna 200 con 0 afectadas

- **WHEN** se envía PATCH sobre una tupla materia×carrera×cohorte sin asignaciones
- **THEN** el sistema retorna 200 con `{"afectadas": 0}`

#### Scenario: Vigencia inválida (desde > hasta) retorna error

- **WHEN** se envía PATCH con `desde=2026-07-01` y `hasta=2026-06-30`
- **THEN** el sistema retorna 422 con error de validación

#### Scenario: Modificación registra auditoría

- **WHEN** se completa una modificación de vigencia
- **THEN** el sistema registra un evento de auditoría con código `ASIGNACION_MODIFICAR`, cantidad de asignaciones afectadas y nuevos valores

#### Scenario: Modificación requiere permiso equipos:asignar

- **WHEN** un usuario sin permiso `equipos:asignar` envía PATCH
- **THEN** el sistema retorna 403 Forbidden
