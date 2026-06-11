## ADDED Requirements

### Requirement: Clonación de equipo docente entre cohortes (RN-12)

El sistema SHALL proveer un endpoint `POST /api/v1/equipos/clonar` que duplica todas las asignaciones **vigentes** de un equipo origen (materia × carrera × cohorte) hacia un equipo destino, actualizando las fechas de vigencia. Solo clona asignaciones vigentes en la fecha de la operación.

#### Scenario: Clonación exitosa de equipo completo

- **WHEN** un COORDINADOR envía POST `/api/v1/equipos/clonar` con:
  ```json
  {
    "origen_materia_id": "<uuid>",
    "origen_carrera_id": "<uuid>",
    "origen_cohorte_id": "<uuid>",
    "destino_materia_id": "<uuid>",
    "destino_carrera_id": "<uuid>",
    "destino_cohorte_id": "<uuid>",
    "nuevo_desde": "2026-08-01",
    "nuevo_hasta": "2026-12-31"
  }
  ```
- **THEN** el sistema duplica todas las asignaciones vigentes del origen, creando nuevas asignaciones en el destino con `desde=2026-08-01`, `hasta=2026-12-31`, y retorna 201 con la lista de asignaciones creadas

#### Scenario: Clonación solo duplica asignaciones vigentes

- **WHEN** el equipo origen tiene 3 asignaciones vigentes y 2 vencidas
- **THEN** el sistema clona solo las 3 vigentes; las 2 vencidas NO se duplican

#### Scenario: Clonación con equipo origen sin vigentes retorna error

- **WHEN** el equipo origen existe pero ninguna asignación está vigente
- **THEN** el sistema retorna 422 con mensaje "El equipo origen no tiene asignaciones vigentes para clonar"

#### Scenario: Clonación con equipo destino ya existente rechaza

- **WHEN** el equipo destino ya tiene asignaciones y se intenta clonar sobre él
- **THEN** el sistema retorna 409 Conflict con mensaje "El equipo destino ya tiene asignaciones"

#### Scenario: Clonación registra auditoría

- **WHEN** se completa una clonación exitosa
- **THEN** el sistema registra un evento de auditoría con código `ASIGNACION_MODIFICAR`, cantidad de asignaciones clonadas, origen y destino

#### Scenario: Clonación requiere permiso equipos:asignar

- **WHEN** un usuario sin permiso `equipos:asignar` envía POST `/api/v1/equipos/clonar`
- **THEN** el sistema retorna 403 Forbidden
