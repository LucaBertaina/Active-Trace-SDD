## ADDED Requirements

### Requirement: COORDINADOR/ADMIN crea aviso
El sistema SHALL permitir crear avisos con alcance, severidad, vigencia, roles destinatarios y opción de acknowledgment (F3.5).

#### Scenario: Creación de aviso global
- **WHEN** el usuario completa el formulario con título, cuerpo, alcance=global, severidad, roles destinatarios, fechas de vigencia, orden y require_ack
- **THEN** el sistema envía POST a `/api/v1/avisos` y muestra el aviso en la tabla

#### Scenario: Creación de aviso con alcance por materia
- **WHEN** el usuario selecciona alcance=por materia
- **THEN** el sistema muestra un selector de materia adicional
- **AND** al guardar, el aviso queda asociado a esa materia

#### Scenario: Creación de aviso con alcance por cohorte
- **WHEN** el usuario selecciona alcance=por cohorte
- **THEN** el sistema muestra un selector de cohorte adicional
- **AND** al guardar, el aviso queda asociado a esa cohorte

### Requirement: COORDINADOR/ADMIN lista y filtra avisos
El sistema SHALL mostrar todos los avisos del tenant con filtros.

#### Scenario: Listado con filtros
- **WHEN** el usuario navega a la vista de avisos
- **THEN** el sistema muestra tabla paginada con columnas: título, alcance, severidad, vigencia, estado, require_ack
- **AND** los filtros permiten buscar por: título, severidad, estado (activo/inactivo), alcance, rango de fechas

### Requirement: COORDINADOR/ADMIN edita aviso
El sistema SHALL permitir modificar un aviso existente.

#### Scenario: Edición de aviso
- **WHEN** el usuario selecciona editar un aviso
- **THEN** el sistema pre-carga el formulario con todos los campos
- **AND** al confirmar, envía PUT a `/api/v1/avisos/{id}` y actualiza la tabla

### Requirement: COORDINADOR/ADMIN elimina aviso
El sistema SHALL permitir soft-delete de avisos.

#### Scenario: Eliminación de aviso
- **WHEN** el usuario confirma la eliminación de un aviso
- **THEN** el sistema envía DELETE a `/api/v1/avisos/{id}` y el aviso desaparece de la tabla activa

### Requirement: COORDINADOR/ADMIN publica/despublica aviso
El sistema SHALL tener un toggle para activar/desactivar un aviso sin eliminarlo.

#### Scenario: Toggle de publicación
- **WHEN** el usuario cambia el estado activo/inactivo de un aviso
- **THEN** el sistema envía PUT al endpoint y actualiza el badge de estado en la tabla

### Requirement: Usuario acusa recibo de aviso
El sistema SHALL permitir a los usuarios destinatarios confirmar la lectura de un aviso que lo requiera.

#### Scenario: Acknowledgment de aviso
- **WHEN** un usuario con roles destinatarios ve un aviso con require_ack=true
- **THEN** el sistema muestra un botón "Confirmar lectura"
- **AND** al hacer clic, envía POST a `/api/v1/avisos/{id}/ack` y marca el aviso como leído
