## ADDED Requirements

### Requirement: Docente puede ver sus equipos asignados

El sistema SHALL proveer un endpoint `GET /api/v1/equipos/mis-equipos` que retorna todas las asignaciones del usuario autenticado (PROFESOR, TUTOR, NEXO, COORDINADOR) dentro de su tenant, con el detalle del equipo: materia, carrera, cohorte, comisiones, rol, vigencia y estado.

#### Scenario: Docente ve sus equipos sin filtros

- **WHEN** un PROFESOR autenticado envía GET `/api/v1/equipos/mis-equipos`
- **THEN** el sistema retorna todas sus asignaciones activas y vencidas, cada una con `materia_id`, `carrera_id`, `cohorte_id`, `comisiones`, `rol_id`, `desde`, `hasta`, `estado_vigencia` (VIGENTE/VENCIDA)

#### Scenario: Docente filtra equipos por estado vigente

- **WHEN** un TUTOR autenticado envía GET `/api/v1/equipos/mis-equipos?vigente=true`
- **THEN** el sistema retorna solo las asignaciones actualmente vigentes del usuario

#### Scenario: Docente filtra equipos por materia

- **WHEN** un PROFESOR envía GET `/api/v1/equipos/mis-equipos?materia_id=<uuid>`
- **THEN** el sistema retorna solo las asignaciones para esa materia

#### Scenario: Docente filtra equipos por carrera

- **WHEN** un PROFESOR envía GET `/api/v1/equipos/mis-equipos?carrera_id=<uuid>`
- **THEN** el sistema retorna solo las asignaciones para esa carrera

#### Scenario: Docente filtra equipos por cohorte

- **WHEN** un PROFESOR envía GET `/api/v1/equipos/mis-equipos?cohorte_id=<uuid>`
- **THEN** el sistema retorna solo las asignaciones para esa cohorte

#### Scenario: Docente filtra equipos por rol

- **WHEN** un usuario envía GET `/api/v1/equipos/mis-equipos?rol_id=<uuid>`
- **THEN** el sistema retorna solo las asignaciones con ese rol

#### Scenario: Combinación de filtros

- **WHEN** un PROFESOR envía GET `/api/v1/equipos/mis-equipos?vigente=true&materia_id=<uuid>&rol_id=<uuid>`
- **THEN** el sistema retorna solo las asignaciones vigentes que coinciden con la materia y rol especificados

#### Scenario: Endpoint requiere autenticación

- **WHEN** un request no autenticado envía GET `/api/v1/equipos/mis-equipos`
- **THEN** el sistema retorna 401 Unauthorized

#### Scenario: Usuario sin permiso equipos:ver es rechazado

- **WHEN** un usuario sin el permiso `equipos:ver` envía GET `/api/v1/equipos/mis-equipos`
- **THEN** el sistema retorna 403 Forbidden

### Requirement: COORDINADOR/ADMIN pueden consultar cualquier equipo del tenant

El sistema SHALL proveer un endpoint `GET /api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}` para que COORDINADOR/ADMIN consulten todas las asignaciones de un equipo específico.

#### Scenario: COORDINADOR consulta equipo completo

- **WHEN** un COORDINADOR envía GET `/api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}`
- **THEN** el sistema retorna todas las asignaciones que comparten esa materia×carrera×cohorte dentro del tenant, con `estado_vigencia` computado

#### Scenario: Equipo no existe retorna lista vacía

- **WHEN** se consulta `/api/v1/equipos/{uuid1}/{uuid2}/{uuid3}` sin asignaciones
- **THEN** el sistema retorna 200 con una lista vacía `[]`

#### Scenario: ADMIN consulta equipo de otro tenant

- **WHEN** un ADMIN del tenant A consulta un equipo que existe solo en el tenant B
- **THEN** el sistema retorna lista vacía (aislamiento multi-tenant)

### Requirement: AsignacionRepository soporta filtro por cohorte_id

El repositorio SHALL aceptar `cohorte_id` como filtro en `get_many_with_filters()`, para ser usado tanto por el endpoint de mis-equipos como por el endpoint de listado general.

#### Scenario: Filtrar asignaciones por cohorte

- **WHEN** se invoca `get_many_with_filters(cohorte_id=<uuid>)`
- **THEN** la query incluye `WHERE cohorte_id = <uuid>`
