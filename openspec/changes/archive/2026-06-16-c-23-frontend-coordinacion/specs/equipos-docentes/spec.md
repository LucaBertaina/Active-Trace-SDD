## ADDED Requirements

### Requirement: Usuario ve sus equipos docentes
El sistema SHALL mostrar al usuario autenticado las comisiones y materias en las que está asignado (F4.2).

#### Scenario: Carga exitosa de mis equipos
- **WHEN** el usuario navega a la vista "Mis equipos"
- **THEN** el sistema muestra una tabla con: materia, carrera, cohorte, rol, comisiones, vigencia y estado
- **AND** la tabla soporta filtros: estado, materia, rol, carrera, cohorte

#### Scenario: Error al cargar equipos
- **WHEN** la API responde con error
- **THEN** el sistema muestra un mensaje de error con opción de reintentar

### Requirement: ADMIN gestiona usuarios del equipo docente
El sistema SHALL permitir a ADMIN el alta, edición y activación/desactivación de usuarios con rol docente (F4.1).

#### Scenario: ADMIN crea usuario docente
- **WHEN** el ADMIN completa el formulario con nombre, identificación fiscal, datos bancarios, regional, rol (PROFESOR/TUTOR/NEXO/COORDINADOR)
- **THEN** el sistema envía POST a `/api/v1/usuarios/equipo-docente` y muestra el nuevo usuario en la tabla

#### Scenario: ADMIN edita usuario docente
- **WHEN** el ADMIN selecciona editar un usuario existente
- **THEN** el sistema pre-carga el formulario con los datos actuales
- **AND** al confirmar, envía PUT al endpoint y refresca la tabla

#### Scenario: ADMIN activa/desactiva usuario
- **WHEN** el ADMIN cambia el estado de un usuario
- **THEN** el sistema envía PATCH al endpoint y actualiza el estado en la tabla sin recargar

### Requirement: COORDINADOR consulta asignaciones
El sistema SHALL mostrar todas las asignaciones activas del tenant con filtros (F4.3).

#### Scenario: Vista de asignaciones con filtros
- **WHEN** el COORDINADOR navega a la vista de asignaciones
- **THEN** el sistema muestra tabla paginada con filtros: materia, carrera, cohorte, docente, rol
- **AND** cada fila muestra docente, rol, materia, carrera, cohorte, vigencia, estado

### Requirement: COORDINADOR asigna docentes individualmente
El sistema SHALL permitir asignar un docente a una materia × carrera × cohorte × rol con vigencia (F4.3).

#### Scenario: Asignación individual exitosa
- **WHEN** el COORDINADOR selecciona docente, materia, carrera, cohorte, rol y fechas de vigencia
- **THEN** el sistema envía POST a `/api/v1/equipos/asignar` y refresca la tabla de asignaciones

#### Scenario: Error por asignación duplicada
- **WHEN** el COORDINADOR intenta asignar un docente que ya tiene asignación activa para la misma materia×carrera×cohorte
- **THEN** el sistema muestra error "El docente ya tiene una asignación activa"

### Requirement: COORDINADOR asigna docentes masivamente
El sistema SHALL permitir seleccionar múltiples docentes y asignarlos en bloque (F4.4).

#### Scenario: Asignación masiva exitosa
- **WHEN** el COORDINADOR selecciona múltiples docentes y define materia, carrera, cohorte, rol y vigencia común
- **THEN** el sistema envía POST a `/api/v1/equipos/asignar-masiva` y muestra resumen con cantidad de asignaciones creadas

#### Scenario: Error parcial en asignación masiva
- **WHEN** algunos docentes ya tienen asignaciones activas
- **THEN** el sistema muestra detalle de asignaciones exitosas y conflictos

### Requirement: COORDINADOR clona equipo entre períodos
El sistema SHALL permitir duplicar asignaciones de un equipo origen a un destino (F4.5).

#### Scenario: Clonación exitosa
- **WHEN** el COORDINADOR selecciona equipo origen (materia × carrera × cohorte) y destino
- **THEN** el sistema envía POST a `/api/v1/equipos/clonar` y muestra resumen de asignaciones clonadas

#### Scenario: Error por cohorte destino ya con asignaciones
- **WHEN** la cohorte destino ya tiene asignaciones para la materia seleccionada
- **THEN** el sistema muestra advertencia y pide confirmación antes de sobrescribir

### Requirement: COORDINADOR modifica vigencia de equipo
El sistema SHALL permitir actualizar fechas de vigencia de todas las asignaciones de un equipo (F4.6).

#### Scenario: Actualización de vigencia exitosa
- **WHEN** el COORDINADOR selecciona un equipo y establece nuevas fechas desde/hasta
- **THEN** el sistema envía PUT a `/api/v1/equipos/{id}/vigencia` y refleja los cambios en la tabla

### Requirement: COORDINADOR exporta equipo docente
El sistema SHALL generar un archivo descargable con el detalle de asignaciones (F4.7).

#### Scenario: Exportación exitosa
- **WHEN** el COORDINADOR hace clic en "Exportar" 
- **THEN** el sistema descarga un archivo XLSX con las asignaciones filtradas actuales
