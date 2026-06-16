## ADDED Requirements

### Requirement: Profesor puede importar calificaciones desde archivo
El sistema SHALL permitir al profesor subir un archivo xlsx o csv con calificaciones. El sistema SHALL validar el formato del archivo (tipo MIME: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, text/csv, application/vnd.ms-excel) y mostrar un preview de las actividades detectadas antes de confirmar la importación. El profesor SHALL poder seleccionar/deseleccionar qué actividades incluir en la importación.

#### Scenario: Upload de archivo válido
- **WHEN** el profesor selecciona un archivo xlsx/csv válido y lo suelta en el dropzone
- **THEN** el sistema envía el archivo a `POST /api/v1/materias/{materiaId}/calificaciones/importar`, muestra un preview de las actividades detectadas en una DataTable, con checkboxes para seleccionar

#### Scenario: Archivo con formato inválido
- **WHEN** el profesor intenta subir un archivo .pdf o .txt
- **THEN** el dropzone muestra error "Formato no soportado. Usá archivos .xlsx o .csv"

#### Scenario: Archivo corrupto
- **WHEN** el archivo subido no puede ser parseado por el backend
- **THEN** el sistema muestra el error devuelto por la API con mensaje descriptivo

#### Scenario: Confirmar importación con actividades seleccionadas
- **WHEN** el profesor selecciona algunas actividades del preview y hace clic en "Confirmar importación"
- **THEN** el sistema envía `POST /api/v1/materias/{materiaId}/calificaciones/confirmar` con el listado de actividades seleccionadas, y muestra un mensaje de éxito con la cantidad de calificaciones importadas

#### Scenario: Importación sin actividades seleccionadas
- **WHEN** el profesor hace clic en "Confirmar importación" sin haber seleccionado ninguna actividad
- **THEN** el botón está deshabilitado y se muestra "Seleccioná al menos una actividad para importar"

#### Scenario: Error de red durante importación
- **WHEN** la conexión falla durante la importación
- **THEN** se muestra error "No se pudo conectar con el servidor. Revisá tu conexión e intentá de nuevo" con botón "Reintentar"

### Requirement: Profesor puede ver estado de importación
El sistema SHALL mostrar indicadores visuales del estado de la importación: uploading (spinner), processing (barra de progreso), success (badge verde), error (badge rojo con mensaje).

#### Scenario: Loading durante upload
- **WHEN** el archivo se está subiendo al servidor
- **THEN** se muestra un spinner con texto "Subiendo archivo..."

#### Scenario: Procesamiento exitoso
- **WHEN** la importación se completa exitosamente
- **THEN** se muestra badge verde con "Importación completada" y resumen de datos importados
