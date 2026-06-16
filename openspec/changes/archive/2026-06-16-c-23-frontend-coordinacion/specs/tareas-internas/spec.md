## ADDED Requirements

### Requirement: Usuario ve sus tareas asignadas
El sistema SHALL mostrar al usuario autenticado las tareas que le fueron asignadas (F8.1).

#### Scenario: Vista de mis tareas
- **WHEN** el usuario navega a "Mis tareas"
- **THEN** el sistema muestra tabla con: título, materia, asignador, estado, fecha de creación, días transcurridos
- **AND** los filtros permiten buscar por: estado, materia, asignador

#### Scenario: Tarea sin materia asociada
- **WHEN** una tarea no tiene materia asociada
- **THEN** la columna materia muestra "General"

### Requirement: COORDINADOR crea tarea
El sistema SHALL permitir crear tareas con asignación a un docente, materia opcional, descripción y criterio de cierre (F8.2).

#### Scenario: Creación de tarea exitosa
- **WHEN** el COORDINADOR completa el formulario con título, descripción, docente asignado, materia opcional, criterio de cierre
- **THEN** el sistema envía POST a `/api/v1/tareas` y la tarea aparece en el panel del docente asignado con estado "Abierta"

#### Scenario: Validación de campos requeridos
- **WHEN** el COORDINADOR intenta crear una tarea sin título ni docente asignado
- **THEN** el sistema muestra errores de validación en los campos requeridos

### Requirement: Usuario cambia estado de tarea
El sistema SHALL permitir al asignado actualizar el estado de una tarea (F8.1).

#### Scenario: Cambio de estado exitoso
- **WHEN** el usuario asignado selecciona un nuevo estado para la tarea
- **THEN** el sistema envía PUT a `/api/v1/tareas/{id}/estado` y actualiza el badge de estado

### Requirement: Usuario comenta en tarea
El sistema SHALL permitir agregar comentarios al hilo de una tarea (F8.1).

#### Scenario: Agregar comentario
- **WHEN** el usuario escribe un comentario y lo envía
- **THEN** el sistema envía POST a `/api/v1/tareas/{id}/comentarios` y el comentario aparece en el hilo

### Requirement: COORDINADOR delega tarea
El sistema SHALL permitir delegar una tarea a otro docente (F8.2).

#### Scenario: Delegación exitosa
- **WHEN** el COORDINADOR selecciona delegar una tarea y elige un nuevo docente asignado
- **THEN** el sistema envía POST a `/api/v1/tareas/{id}/delegar` y la tarea aparece en el panel del nuevo asignado

### Requirement: COORDINADOR administra tareas globalmente
El sistema SHALL mostrar todas las tareas del tenant con filtros avanzados (F8.3).

#### Scenario: Vista global de tareas
- **WHEN** el COORDINADOR navega a la administración de tareas
- **THEN** el sistema muestra tabla paginada con filtros: docente asignado, asignador, materia, estado, búsqueda libre
- **AND** el COORDINADOR puede cambiar estado y leer comentarios de cualquier tarea
