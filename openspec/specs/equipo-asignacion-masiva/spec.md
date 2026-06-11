## ADDED Requirements

### Requirement: Asignación masiva de docentes a un equipo

El sistema SHALL proveer un endpoint `POST /api/v1/equipos/asignacion-masiva` que permite a COORDINADOR/ADMIN asignar múltiples docentes en bloque a una combinación materia × carrera × cohorte × rol con una vigencia definida.

#### Scenario: Asignación masiva exitosa

- **WHEN** un COORDINADOR envía POST `/api/v1/equipos/asignacion-masiva` con:
  ```json
  {
    "usuario_ids": ["<uuid1>", "<uuid2>", "<uuid3>"],
    "materia_id": "<uuid>",
    "carrera_id": "<uuid>",
    "cohorte_id": "<uuid>",
    "rol_id": "<uuid>",
    "comisiones": ["A", "B"],
    "desde": "2026-03-01",
    "hasta": "2026-07-31",
    "responsable_id": "<uuid>"
  }
  ```
- **THEN** el sistema crea 3 asignaciones (una por usuario) con los mismos valores de contexto y fechas, y retorna 201 con la lista de asignaciones creadas

#### Scenario: Asignación masiva con usuario inexistente falla toda la operación

- **WHEN** se envía POST `/api/v1/equipos/asignacion-masiva` con un `usuario_id` que no existe en el tenant
- **THEN** el sistema retorna 422 Unprocessable Entity con detalle de los IDs inválidos, y NO crea ninguna asignación (transaccional)

#### Scenario: Asignación masiva requiere permiso equipos:asignar

- **WHEN** un PROFESOR sin permiso `equipos:asignar` envía POST `/api/v1/equipos/asignacion-masiva`
- **THEN** el sistema retorna 403 Forbidden

#### Scenario: Asignación masiva registra auditoría

- **WHEN** se completa una asignación masiva exitosa
- **THEN** el sistema registra un evento de auditoría con código `ASIGNACION_MODIFICAR`, cantidad de asignaciones creadas y contexto de la operación

#### Scenario: Validación de datos requeridos

- **WHEN** se envía POST `/api/v1/equipos/asignacion-masiva` sin `desde` o sin `usuario_ids` vacío
- **THEN** el sistema retorna 422 con error de validación
