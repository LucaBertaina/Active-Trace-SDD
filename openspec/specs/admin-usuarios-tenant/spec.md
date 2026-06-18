# admin-usuarios-tenant Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Listado de usuarios del tenant

El sistema SHALL mostrar un listado paginado de usuarios del tenant con filtros.

#### Scenario: Listado exitoso
- **WHEN** el usuario ADMIN navega a `/admin/usuarios`
- **THEN** el sistema llama a GET `/api/v1/admin/usuarios/?limit=:n&offset=:m`
- **THEN** el sistema muestra una tabla con columnas: nombre, apellido, email, legajo, regional, estado (ACTIVO/INACTIVO)
- **THEN** el sistema NO muestra campos PII (DNI, CUIL, CBU) en el listado

#### Scenario: Filtros aplicados
- **WHEN** el usuario ingresa texto en el campo de búsqueda
- **THEN** el sistema llama a GET `/api/v1/admin/usuarios/?search=:texto`
- **WHEN** el usuario selecciona un filtro de estado o regional
- **THEN** el sistema agrega los parámetros correspondientes

#### Scenario: Paginación
- **WHEN** hay más de `limit` usuarios
- **THEN** el sistema muestra controles de paginación

#### Scenario: Listado vacío
- **WHEN** no hay usuarios
- **THEN** el sistema muestra "No hay usuarios registrados"

### Requirement: Creación de usuario

El sistema SHALL permitir crear un nuevo usuario en el tenant.

#### Scenario: Creación exitosa
- **WHEN** el usuario completa el formulario (nombre, apellido, email, password, legajo opcional, DNI, CUIL, CBU, regional, modalidad_cobro) y envía
- **THEN** el sistema valida con Zod (email válido, password ≥8 chars, campos requeridos)
- **THEN** el sistema llama a POST `/api/v1/admin/usuarios/`
- **THEN** el sistema muestra toast de éxito y redirige al listado

#### Scenario: Email duplicado
- **WHEN** el email ya existe en el tenant
- **THEN** el backend responde 409 Conflict
- **THEN** el sistema muestra el error en el formulario

### Requirement: Edición de usuario

El sistema SHALL permitir editar un usuario existente.

#### Scenario: Edición exitosa
- **WHEN** el usuario hace clic en "Editar" sobre un usuario
- **THEN** el sistema navega a `/admin/usuarios/:id/editar` con formulario precargado
- **THEN** el sistema llama a GET `/api/v1/admin/usuarios/{id}` para obtener datos actuales
- **WHEN** el usuario modifica campos (excepto password que es opcional) y envía
- **THEN** el sistema llama a PATCH `/api/v1/admin/usuarios/{id}`
- **THEN** el sistema muestra toast de éxito y redirige al listado

### Requirement: Desactivación de usuario

El sistema SHALL permitir desactivar un usuario (soft-delete).

#### Scenario: Desactivación exitosa
- **WHEN** el usuario hace clic en "Desactivar" y confirma
- **THEN** el sistema llama a DELETE `/api/v1/admin/usuarios/{id}`
- **THEN** el sistema muestra toast de éxito y actualiza el listado

