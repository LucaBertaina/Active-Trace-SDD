## ADDED Requirements

### Requirement: Profesor puede importar reporte de entregas sin corregir
El sistema SHALL permitir al profesor subir un archivo con el reporte de completitud de entregas (formato definido por el backend). El upload SHALL usar `POST /api/v1/materias/{materiaId}/entregas-sin-corregir/importar`. Tras el upload, el sistema SHALL mostrar la tabla de entregas sin corregir con el cruce de datos.

#### Scenario: Upload de reporte de entregas
- **WHEN** el profesor sube un archivo válido de reporte de entregas
- **THEN** el sistema envía el archivo al endpoint de importación y muestra la tabla de entregas sin corregir

#### Scenario: Error en upload de reporte
- **WHEN** el archivo subido no es válido o el backend rechaza el procesamiento
- **THEN** se muestra mensaje de error con detalle

### Requirement: Profesor puede ver listado de entregas sin corregir
El sistema SHALL mostrar una DataTable con las entregas que están pendientes de corrección, según el cruce entre el reporte de completitud y las calificaciones importadas. Los datos SHALL obtenerse de `GET /api/v1/materias/{materiaId}/entregas-sin-corregir`.

#### Scenario: Tabla de entregas sin corregir
- **WHEN** el profesor está en el tab "Entregas" y hay datos cargados
- **THEN** se muestra DataTable con columnas: Alumno, Actividad, Fecha de entrega, Días sin corregir, Estado (Pendiente)

#### Scenario: Sin entregas sin corregir
- **WHEN** no hay entregas pendientes de corrección
- **THEN** se muestra "No hay entregas sin corregir" con badge verde

### Requirement: Profesor puede exportar listado de entregas sin corregir
El sistema SHALL permitir descargar un archivo con el listado de entregas sin corregir. El archivo SHALL obtenerse de `GET /api/v1/materias/{materiaId}/entregas-sin-corregir/export` y descargarse automáticamente.

#### Scenario: Exportar listado
- **WHEN** el profesor hace clic en "Exportar"
- **THEN** el sistema descarga el archivo generado por el backend con el listado de entregas sin corregir

#### Scenario: Exportar sin datos
- **WHEN** el profesor hace clic en "Exportar" pero no hay entregas sin corregir cargadas
- **THEN** el botón está deshabilitado con tooltip "No hay datos para exportar"
