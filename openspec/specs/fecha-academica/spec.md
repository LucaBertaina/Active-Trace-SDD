## ADDED Requirements

### Requirement: Crear fecha académica

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` crear una fecha académica asociada a una materia y cohorte. La fecha académica SHALL definir: materia_id, cohorte_id, tipo (Parcial | TP | Coloquio | Recuperatorio), numero de instancia, periodo (ej: "2026-1"), fecha y título descriptivo.

#### Scenario: Creación exitosa de fecha académica
- **WHEN** un COORDINADOR crea una fecha académica con materia_id="M1", cohorte_id="C1", tipo="Parcial", numero=1, periodo="2026-1", fecha="2026-08-15", titulo="1er Parcial"
- **THEN** el sistema crea un registro en `fecha_academica` con los datos provistos

#### Scenario: Rechazo sin permiso estructura:gestionar
- **WHEN** un ALUMNO intenta crear una fecha académica
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Listar fechas académicas

El sistema SHALL permitir listar fechas académicas con filtros opcionales por materia_id, cohorte_id, tipo y periodo. Los resultados SHALL ordenarse por fecha ascendente.

#### Scenario: Listado filtrado por materia y periodo
- **WHEN** un COORDINADOR consulta fechas académicas con materia_id="M1" y periodo="2026-1"
- **THEN** el sistema retorna solo las fechas de esa materia y periodo, ordenadas por fecha ascendente

### Requirement: Obtener fecha académica por ID

El sistema SHALL permitir obtener una fecha académica individual por su ID.

#### Scenario: Consulta exitosa
- **WHEN** un COORDINADOR consulta una fecha académica existente con id="FA1"
- **THEN** el sistema retorna el registro completo con todos sus campos

#### Scenario: Consulta de fecha inexistente retorna 404
- **WHEN** un COORDINADOR consulta una fecha académica con id="NO_EXISTE"
- **THEN** el sistema retorna error 404

### Requirement: Actualizar fecha académica

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` actualizar los campos editables de una fecha académica (fecha, título, tipo, numero, periodo).

#### Scenario: Actualización exitosa de fecha
- **WHEN** un COORDINADOR actualiza la fecha de "FA1" a "2026-08-20"
- **THEN** el sistema actualiza el registro y retorna los datos actualizados

### Requirement: Eliminar fecha académica (soft delete)

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` soft-deletear una fecha académica. El registro SHALL conservar su `deleted_at` seteado.

#### Scenario: Soft-delete exitoso
- **WHEN** un COORDINADOR soft-deletea una fecha académica con id="FA1"
- **THEN** el sistema setea `deleted_at` en el registro

### Requirement: Auditoría de creación de fecha académica

El sistema SHALL registrar en AuditLog la creación de cada fecha académica con código de acción `FECHA_ACADEMICA_CREAR`.

#### Scenario: Registro de auditoría al crear fecha
- **WHEN** un COORDINADOR crea una fecha académica
- **THEN** el sistema crea un AuditLog con accion="FECHA_ACADEMICA_CREAR"
