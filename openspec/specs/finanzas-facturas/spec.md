# finanzas-facturas Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Listado de facturas

El sistema SHALL mostrar un listado paginado de facturas con filtros por usuario, período y estado.

#### Scenario: Listado exitoso
- **WHEN** el usuario FINANZAS navega a `/finanzas/facturas`
- **THEN** el sistema llama a GET `/api/v1/facturas/?limit=:n&offset=:m`
- **THEN** el sistema muestra una tabla con columnas: usuario, período, monto, estado (Pendiente/Abonada), fecha_creación

#### Scenario: Filtros aplicados
- **WHEN** el usuario selecciona un filtro de estado (Pendiente/Abonada) o período
- **THEN** el sistema agrega los parámetros a la query
- **THEN** el sistema actualiza la tabla

### Requirement: Creación de factura

El sistema SHALL permitir crear una nueva factura para un docente facturante.

#### Scenario: Creación exitosa
- **WHEN** el usuario completa el formulario (usuario, período, monto, descripción opcional) y envía
- **THEN** el sistema valida con Zod (monto > 0, período formato YYYY-MM, usuario requerido)
- **THEN** el sistema llama a POST `/api/v1/facturas/`
- **THEN** el sistema muestra un toast de éxito
- **THEN** el sistema redirige al listado

#### Scenario: Usuario no encontrado
- **WHEN** el usuario selecciona un usuario que no existe o no es facturante
- **THEN** el backend responde 400/404
- **THEN** el sistema muestra el error del backend en un toast

### Requirement: Cambio de estado de factura (Pendiente → Abonada)

El sistema SHALL permitir marcar una factura como Abonada.

#### Scenario: Cambio exitoso
- **WHEN** el usuario hace clic en "Marcar como Abonada" sobre una factura en estado Pendiente
- **WHEN** el usuario confirma en un diálogo
- **THEN** el sistema llama a PATCH `/api/v1/facturas/{id}/estado` con `{ estado: "ABONADA" }`
- **THEN** el sistema muestra un toast de éxito
- **THEN** el sistema actualiza el listado

#### Scenario: Factura ya abonada
- **WHEN** el usuario intenta cambiar estado de una factura ya Abonada
- **THEN** el backend responde 409 Conflict
- **THEN** el sistema muestra un toast con el mensaje del backend

### Requirement: Ver detalle de factura

El sistema SHALL mostrar el detalle de una factura individual.

#### Scenario: Detalle
- **WHEN** el usuario hace clic en una factura del listado
- **THEN** el sistema llama a GET `/api/v1/facturas/{id}`
- **THEN** el sistema muestra: usuario, período, monto, estado, fecha_creación, descripción
- **THEN** si está Pendiente, muestra botón "Marcar como Abonada"

