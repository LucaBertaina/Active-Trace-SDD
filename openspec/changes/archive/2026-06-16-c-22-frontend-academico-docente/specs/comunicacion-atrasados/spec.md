## ADDED Requirements

### Requirement: Profesor puede seleccionar alumnos atrasados para comunicar
El sistema SHALL mostrar una lista de alumnos atrasados (proveniente del análisis) con checkboxes multiselect. El profesor SHALL poder seleccionar/deseleccionar alumnos individualmente, o usar "Seleccionar todos" / "Deseleccionar todos". Los alumnos seleccionados se muestran en un contador.

#### Scenario: Selección múltiple
- **WHEN** el profesor está en el tab "Comunicación" y hay alumnos atrasados
- **THEN** se muestra una tabla con checkboxes, un contador "X seleccionados" y botones "Seleccionar todos" / "Deseleccionar todos"

#### Scenario: Sin alumnos para comunicar
- **WHEN** no hay alumnos atrasados
- **THEN** se muestra mensaje "No hay alumnos atrasados para comunicar" y el resto del tab está deshabilitado

### Requirement: Profesor puede previsualizar mensaje antes de enviar
El sistema SHALL permitir al profesor obtener una previsualización del mensaje que se enviará a los alumnos seleccionados. El preview SHALL obtenerse de `POST /api/v1/comunicaciones/preview`.

#### Scenario: Preview de mensaje
- **WHEN** el profesor selecciona alumnos y hace clic en "Vista previa"
- **THEN** se muestra el contenido del mensaje en una Card, con los nombres de los alumnos destinatarios

#### Scenario: Preview sin selección
- **WHEN** el profesor hace clic en "Vista previa" sin haber seleccionado alumnos
- **THEN** se muestra mensaje "Seleccioná al menos un alumno para ver la vista previa"

### Requirement: Profesor puede enviar comunicación a alumnos seleccionados
El sistema SHALL enviar el mensaje a los alumnos seleccionados usando `POST /api/v1/comunicaciones/enviar`. Tras el envío, el sistema SHALL iniciar el tracking en tiempo real.

#### Scenario: Envío exitoso
- **WHEN** el profesor confirma el preview y hace clic en "Enviar"
- **THEN** el sistema envía la comunicación, muestra "Comunicación enviada correctamente" e inicia el tracking de estado

#### Scenario: Error de envío
- **WHEN** la API de envío falla
- **THEN** se muestra mensaje de error con detalle y botón "Reintentar"

### Requirement: Profesor puede ver tracking en tiempo real del envío
El sistema SHALL mostrar el estado de cada comunicación enviada usando polling cada 5s a `GET /api/v1/comunicaciones/{id}/tracking`. El tracking SHALL mostrar badges de estado: Pending (amarillo), Sending (azul), OK (verde), Failed (rojo). El polling SHALL detenerse automáticamente cuando todos los mensajes estén en estado OK o Failed, o después de 2 minutos.

#### Scenario: Tracking en progreso
- **WHEN** la comunicación fue enviada y el tracking está activo
- **THEN** se muestra una tabla con: Alumno, Estado (badge con color), Última actualización. Los estados se actualizan cada 5s

#### Scenario: Tracking completado
- **WHEN** todos los mensajes llegaron a estado OK o Failed
- **THEN** el polling se detiene, se muestra resumen "X enviados, Y fallidos" y el spinner de tracking desaparece

#### Scenario: Tracking timeout
- **WHEN** pasan 2 minutos y aún hay mensajes pendientes
- **THEN** el polling se detiene, se muestra "Algunos mensajes aún están pendientes. Revisá el estado más tarde"

### Requirement: Profesor puede ver historial de comunicaciones
El sistema SHALL mostrar un historial de las últimas comunicaciones enviadas para la comisión, con fecha, cantidad de destinatarios y estado general.

#### Scenario: Historial de comunicaciones
- **WHEN** el profesor hace clic en "Ver historial"
- **THEN** se muestra una lista de comunicaciones anteriores con fecha, resumen y estado global (Completado / Parcial / Fallido)
