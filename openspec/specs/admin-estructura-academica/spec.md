# admin-estructura-academica Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Listado de carreras

El sistema SHALL mostrar el listado de todas las carreras del tenant con opciones de ABM.

#### Scenario: Listado exitoso
- **WHEN** el usuario ADMIN navega a `/admin/carreras`
- **THEN** el sistema llama a GET `/api/v1/admin/carreras`
- **THEN** el sistema muestra una tabla con columnas: código, nombre, descripción, estado (ACTIVA/INACTIVA), created_at
- **THEN** el sistema muestra botones para crear, editar y desactivar

#### Scenario: Listado vacío
- **WHEN** no hay carreras en el tenant
- **THEN** el sistema muestra "No hay carreras configuradas"
- **THEN** el sistema muestra botón "Crear carrera"

### Requirement: Creación de carrera

El sistema SHALL permitir crear una nueva carrera.

#### Scenario: Creación exitosa
- **WHEN** el usuario completa el formulario (código, nombre, descripción opcional) y envía
- **THEN** el sistema valida con Zod (código requerido max 20 chars, nombre requerido max 200 chars)
- **THEN** el sistema llama a POST `/api/v1/admin/carreras`
- **THEN** el sistema muestra toast de éxito y redirige al listado

#### Scenario: Código duplicado
- **WHEN** el código ya existe para el tenant
- **THEN** el backend responde 409 Conflict
- **THEN** el sistema muestra el error del backend en el formulario

### Requirement: Edición de carrera

El sistema SHALL permitir editar una carrera existente.

#### Scenario: Edición exitosa
- **WHEN** el usuario hace clic en "Editar" sobre una carrera
- **THEN** el sistema navega a `/admin/carreras/:id/editar` con formulario precargado
- **WHEN** el usuario modifica y envía
- **THEN** el sistema llama a PATCH `/api/v1/admin/carreras/{id}`
- **THEN** el sistema muestra toast de éxito y redirige al listado

### Requirement: Desactivación de carrera

El sistema SHALL permitir desactivar una carrera (soft-delete, set estado = INACTIVA).

#### Scenario: Desactivación exitosa
- **WHEN** el usuario hace clic en "Desactivar" y confirma
- **THEN** el sistema llama a DELETE `/api/v1/admin/carreras/{id}`
- **THEN** el sistema muestra toast de éxito
- **THEN** el sistema actualiza el listado (carrera aparece como INACTIVA)

#### Scenario: Desactivación con cohortes activas
- **WHEN** la carrera tiene cohortes activas
- **THEN** el backend responde 409 Conflict
- **THEN** el sistema muestra el error: "No se puede desactivar: la carrera tiene cohortes activas"

### Requirement: Listado de cohortes

El sistema SHALL mostrar el listado de cohortes, opcionalmente filtrados por carrera.

#### Scenario: Listado con filtro
- **WHEN** el usuario navega a `/admin/cohortes`
- **THEN** el sistema muestra un selector de carrera (filtro)
- **THEN** el sistema llama a GET `/api/v1/admin/cohortes?carrera_id=:id`
- **THEN** el sistema muestra una tabla con columnas: nombre, carrera, estado, created_at

### Requirement: CRUD de cohortes

El sistema SHALL proporcionar ABM completo para cohortes, siguiendo los mismos patrones que carreras (crear, editar, desactivar).

#### Scenario: Crear cohorte
- **WHEN** el usuario completa el formulario (nombre, carrera) y envía
- **THEN** el sistema llama a POST `/api/v1/admin/cohortes`

#### Scenario: Editar cohorte
- **WHEN** el usuario edita una cohorte
- **THEN** el sistema llama a PATCH `/api/v1/admin/cohortes/{id}`

#### Scenario: Desactivar cohorte
- **WHEN** el usuario desactiva una cohorte
- **THEN** el sistema llama a DELETE `/api/v1/admin/cohortes/{id}`

### Requirement: CRUD de materias

El sistema SHALL proporcionar ABM completo para materias.

#### Scenario: Listado
- **WHEN** el usuario navega a `/admin/materias`
- **THEN** el sistema llama a GET `/api/v1/admin/materias`
- **THEN** el sistema muestra tabla con: código, nombre, estado

#### Scenario: Crear materia
- **WHEN** el usuario completa el formulario (código, nombre) y envía
- **THEN** el sistema llama a POST `/api/v1/admin/materias`

#### Scenario: Editar materia
- **WHEN** el usuario edita una materia
- **THEN** el sistema llama a PATCH `/api/v1/admin/materias/{id}`

#### Scenario: Desactivar materia
- **WHEN** el usuario desactiva una materia
- **THEN** el sistema llama a DELETE `/api/v1/admin/materias/{id}`

