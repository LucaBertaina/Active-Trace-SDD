# finanzas-grilla-salarial Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Listado de salarios base

El sistema SHALL mostrar un listado de todos los salarios base configurados para el tenant.

#### Scenario: Listado exitoso
- **WHEN** el usuario FINANZAS navega a `/finanzas/grilla-salarial`
- **THEN** el sistema llama a GET `/api/v1/salarios/base`
- **THEN** el sistema muestra una tabla con columnas: rol, monto, vigencia_desde, vigencia_hasta, activo
- **THEN** el sistema también muestra los salarios plus (GET `/api/v1/salarios/plus`) en una tabla separada o sección

#### Scenario: Listado vacío
- **WHEN** no hay salarios configurados
- **THEN** el sistema muestra un mensaje "No hay salarios configurados"
- **THEN** el sistema muestra un botón "Crear salario base" y "Crear salario plus"

### Requirement: Creación de salario base

El sistema SHALL permitir crear un nuevo salario base.

#### Scenario: Creación exitosa
- **WHEN** el usuario completa el formulario (rol, monto, vigencia_desde, vigencia_hasta) y envía
- **THEN** el sistema valida el formulario con Zod (monto > 0, fechas válidas)
- **THEN** el sistema llama a POST `/api/v1/salarios/base`
- **THEN** el sistema muestra un toast de éxito
- **THEN** el sistema actualiza el listado

#### Scenario: Validación de formulario
- **WHEN** el usuario ingresa un monto negativo o cero
- **THEN** el sistema muestra error de validación "El monto debe ser mayor a 0"
- **THEN** el sistema no envía la petición

### Requirement: Edición de salario base

El sistema SHALL permitir editar un salario base existente.

#### Scenario: Edición exitosa
- **WHEN** el usuario hace clic en "Editar" sobre un salario base
- **THEN** el sistema abre un diálogo/modal con el formulario precargado
- **WHEN** el usuario modifica campos y envía
- **THEN** el sistema llama a PUT `/api/v1/salarios/base/{id}`
- **THEN** el sistema muestra un toast de éxito y cierra el modal

### Requirement: Eliminación de salario base (soft-delete)

El sistema SHALL permitir eliminar un salario base (soft-delete).

#### Scenario: Eliminación exitosa
- **WHEN** el usuario hace clic en "Eliminar" y confirma en un diálogo
- **THEN** el sistema llama a DELETE `/api/v1/salarios/base/{id}`
- **THEN** el sistema muestra un toast de éxito
- **THEN** el sistema actualiza el listado (el registro desaparece o se marca como inactivo)

### Requirement: CRUD de salarios plus

El sistema SHALL proporcionar ABM completo para salarios plus, con los mismos patrones que salarios base.

#### Scenario: Listar plus
- **WHEN** el usuario ve la grilla salarial
- **THEN** el sistema muestra los salarios plus con columnas: grupo, rol, monto, vigencia_desde, vigencia_hasta

#### Scenario: Crear plus
- **WHEN** el usuario completa el formulario de plus (grupo, rol, monto, vigencia) y envía
- **THEN** el sistema llama a POST `/api/v1/salarios/plus`

#### Scenario: Editar plus
- **WHEN** el usuario edita un plus existente y envía
- **THEN** el sistema llama a PUT `/api/v1/salarios/plus/{id}`

#### Scenario: Eliminar plus
- **WHEN** el usuario elimina un plus y confirma
- **THEN** el sistema llama a DELETE `/api/v1/salarios/plus/{id}`

