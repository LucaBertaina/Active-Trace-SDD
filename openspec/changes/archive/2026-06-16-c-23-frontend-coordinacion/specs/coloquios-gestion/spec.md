## ADDED Requirements

### Requirement: COORDINADOR/ADMIN ve panel de métricas de coloquios
El sistema SHALL mostrar un dashboard con métricas clave de coloquios (F7.1).

#### Scenario: Dashboard con KPIs
- **WHEN** el COORDINADOR navega al panel de coloquios
- **THEN** el sistema muestra tarjetas con: total alumnos cargados, instancias activas, reservas activas, notas registradas
- **AND** muestra gráficos de distribución (Recharts): torta por estado, barras por convocatoria

#### Scenario: Error al cargar métricas
- **WHEN** la API responde con error
- **THEN** el sistema muestra las tarjetas con valor "—" y un mensaje de error

### Requirement: COORDINADOR/ADMIN crea convocatoria de coloquio
El sistema SHALL permitir crear una nueva convocatoria con materia, instancia, días disponibles y cupos (F7.3).

#### Scenario: Creación de convocatoria exitosa
- **WHEN** el COORDINADOR completa el formulario con materia, nombre de instancia, días y cupos por día
- **THEN** el sistema envía POST a `/api/v1/coloquios` y muestra la nueva convocatoria en el listado

#### Scenario: Validación de cupos
- **WHEN** el COORDINADOR ingresa cupos inválidos (cero o negativos)
- **THEN** el sistema muestra error de validación en el campo

### Requirement: COORDINADOR/ADMIN importa alumnos a convocatoria
El sistema SHALL permitir cargar o actualizar el padrón de alumnos habilitados para una convocatoria (F7.2).

#### Scenario: Importación de alumnos exitosa
- **WHEN** el COORDINADOR selecciona una convocatoria y sube el listado de alumnos habilitados
- **THEN** el sistema envía POST a `/api/v1/coloquios/{id}/importar-alumnos` y muestra resumen de importación

### Requirement: COORDINADOR/ADMIN lista convocatorias
El sistema SHALL mostrar todas las convocatorias con métricas operativas (F7.4).

#### Scenario: Listado de convocatorias
- **WHEN** el COORDINADOR navega al listado de convocatorias
- **THEN** el sistema muestra tabla con: materia, instancia, días disponibles, convocados, reservas activas, cupos libres, estado

### Requirement: COORDINADOR/ADMIN edita/cierra convocatoria
El sistema SHALL permitir modificar o cerrar una convocatoria existente (F7.5).

#### Scenario: Editar convocatoria
- **WHEN** el COORDINADOR selecciona editar una convocatoria
- **THEN** el sistema pre-carga el formulario con los datos actuales
- **AND** al confirmar, envía PUT a `/api/v1/coloquios/{id}`

#### Scenario: Cerrar convocatoria
- **WHEN** el COORDINADOR confirma el cierre de una convocatoria
- **THEN** el sistema envía DELETE a `/api/v1/coloquios/{id}` y la convocatoria pasa a estado "Cerrada"

### Requirement: COORDINADOR/ADMIN ve agenda consolidada
El sistema SHALL mostrar la agenda de reservas activas de todas las convocatorias (F7.5).

#### Scenario: Agenda consolidada
- **WHEN** el COORDINADOR navega a la agenda
- **THEN** el sistema muestra un listado de todas las reservas activas con: alumno, materia, día, horario, convocatoria
