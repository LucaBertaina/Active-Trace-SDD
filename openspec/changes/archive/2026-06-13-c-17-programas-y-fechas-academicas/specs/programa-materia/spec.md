## ADDED Requirements

### Requirement: Crear programa de materia

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` crear un programa de materia asociado a una materia, carrera y cohorte específicas. El programa SHALL definir: `materia_id`, `carrera_id`, `cohorte_id`, `titulo` y opcionalmente `referencia_archivo` (referencia al servicio de almacenamiento).

#### Scenario: Creación exitosa de programa de materia
- **WHEN** un COORDINADOR crea un programa de materia con materia_id="M1", carrera_id="C1", cohorte_id="CO1", titulo="Programa de Programación I 2026"
- **THEN** el sistema crea un registro en `programa_materia` con los datos provistos y `cargado_at` seteado a la fecha/hora actual

#### Scenario: Creación con referencia_archivo opcional
- **WHEN** un COORDINADOR crea un programa de materia sin especificar `referencia_archivo`
- **THEN** el sistema crea el registro con `referencia_archivo` en NULL

#### Scenario: Rechazo sin permiso estructura:gestionar
- **WHEN** un ALUMNO intenta crear un programa de materia
- **THEN** el sistema rechaza la operación con error 403

### Requirement: Listar programas de materia

El sistema SHALL permitir listar programas de materia con filtros opcionales por `materia_id`, `carrera_id` y `cohorte_id`. Los resultados SHALL ordenarse por `cargado_at` descendente (más recientes primero).

#### Scenario: Listado filtrado por materia y carrera
- **WHEN** un COORDINADOR consulta programas con materia_id="M1" y carrera_id="C1"
- **THEN** el sistema retorna solo los programas de esa materia y carrera, ordenados por `cargado_at` descendente

#### Scenario: Listado sin filtros retorna todos los programas del tenant
- **WHEN** un COORDINADOR consulta programas sin filtros
- **THEN** el sistema retorna todos los programas del tenant activo, ordenados por `cargado_at` descendente

### Requirement: Obtener programa de materia por ID

El sistema SHALL permitir obtener un programa de materia individual por su ID.

#### Scenario: Consulta exitosa
- **WHEN** un COORDINADOR consulta un programa de materia existente con id="PM1"
- **THEN** el sistema retorna el registro completo con todos sus campos

#### Scenario: Consulta de programa inexistente retorna 404
- **WHEN** un COORDINADOR consulta un programa de materia con id="NO_EXISTE"
- **THEN** el sistema retorna error 404

### Requirement: Eliminar programa de materia (soft delete)

El sistema SHALL permitir a un usuario con permiso `estructura:gestionar` soft-deletear un programa de materia. El registro SHALL conservar su `deleted_at` seteado.

#### Scenario: Soft-delete exitoso
- **WHEN** un COORDINADOR soft-deletea un programa de materia con id="PM1"
- **THEN** el sistema setea `deleted_at` en el registro

#### Scenario: Soft-delete de programa inexistente retorna 404
- **WHEN** un COORDINADOR intenta soft-deletear un programa con id="NO_EXISTE"
- **THEN** el sistema retorna error 404

### Requirement: Auditoría de creación de programa de materia

El sistema SHALL registrar en AuditLog la creación de cada programa de materia con código de acción `PROGRAMA_MATERIA_CREAR`.

#### Scenario: Registro de auditoría al crear programa
- **WHEN** un COORDINADOR crea un programa de materia
- **THEN** el sistema crea un AuditLog con accion="PROGRAMA_MATERIA_CREAR"

### Requirement: Aislamiento multi-tenant

El sistema SHALL garantizar que cada tenant solo pueda acceder a sus propios programas de materia.

#### Scenario: Tenant A no ve programas del Tenant B
- **WHEN** un usuario del Tenant A lista programas de materia
- **THEN** el sistema NO retorna ningún programa perteneciente al Tenant B
