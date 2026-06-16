# perfil-usuario Specification

## Purpose
TBD - created by archiving change c-20-perfil-y-mensajeria-interna. Update Purpose after archive.
## Requirements
### Requirement: Usuario autenticado puede ver su propio perfil

El sistema SHALL exponer un endpoint `GET /api/v1/perfil` que devuelva el perfil completo del usuario autenticado, incluyendo PII descifrada (email, dni, cuil, cbu, alias_cbu) exclusivamente para el propio titular.

#### Scenario: Perfil devuelve datos correctos del usuario autenticado
- **WHEN** un usuario autenticado hace GET /api/v1/perfil
- **THEN** el sistema devuelve 200 OK con todos los campos del usuario: id, tenant_id, nombre, apellidos, email, dni, cuil, cbu, alias_cbu, banco, regional, legajo, legajo_profesional, facturador, estado, created_at, updated_at
- **AND** los campos PII (email, dni, cuil, cbu, alias_cbu) están descifrados

#### Scenario: Perfil requiere autenticación
- **WHEN** un usuario no autenticado hace GET /api/v1/perfil
- **THEN** el sistema devuelve 401 Unauthorized

#### Scenario: Perfil requiere permiso perfil:ver
- **WHEN** un usuario autenticado sin permiso `perfil:ver` hace GET /api/v1/perfil
- **THEN** el sistema devuelve 403 Forbidden

### Requirement: Usuario autenticado puede editar su propio perfil (campos editables)

El sistema SHALL exponer un endpoint `PUT /api/v1/perfil` que permita al usuario autenticado modificar sus campos editables. Los campos editables son: nombre, apellidos, banco, cbu, alias_cbu, regional, email, legajo, legajo_profesional, facturador. El campo cuil NO es editable por el usuario.

#### Scenario: Edición exitosa de campos editables
- **WHEN** un usuario autenticado hace PUT /api/v1/perfil con body `{"nombre": "Nuevo", "apellidos": "Apellido", "banco": "Banco Nación", "cbu": "0000003100000000000001", "alias_cbu": "alias.nuevo"}`
- **THEN** el sistema devuelve 200 OK con los datos actualizados
- **AND** los cambios persisten en la base de datos
- **AND** se registra un audit log con acción `PERFIL_MODIFICAR`

#### Scenario: CUIL no puede ser modificado
- **WHEN** un usuario autenticado hace PUT /api/v1/perfil con body `{"cuil": "20-12345678-9"}`
- **THEN** el sistema ignora el campo cuil (no lo modifica) y devuelve 200 OK
- **AND** el cuil en base de datos permanece sin cambios

#### Scenario: Edición requiere autenticación
- **WHEN** un usuario no autenticado hace PUT /api/v1/perfil
- **THEN** el sistema devuelve 401 Unauthorized

#### Scenario: Edición requiere permiso perfil:editar
- **WHEN** un usuario autenticado sin permiso `perfil:editar` hace PUT /api/v1/perfil
- **THEN** el sistema devuelve 403 Forbidden

#### Scenario: Rechaza campos desconocidos
- **WHEN** un usuario autenticado hace PUT /api/v1/perfil con body `{"campo_inventado": "valor"}`
- **THEN** el sistema devuelve 422 Unprocessable Entity con error de campo extraño

### Requirement: PII se almacena cifrada incluso cuando se edita desde perfil propio

El sistema SHALL cifrar los campos PII (dni, cuil, cbu, alias_cbu, email) usando Fernet AES-256 al persistir cualquier modificación realizada desde el perfil propio.

#### Scenario: CBU se almacena cifrado tras edición
- **WHEN** un usuario autenticado hace PUT /api/v1/perfil con body `{"cbu": "0000003100000000000001"}`
- **THEN** el valor almacenado en la columna `cbu` de la tabla `user` es texto cifrado (no el valor plano)

