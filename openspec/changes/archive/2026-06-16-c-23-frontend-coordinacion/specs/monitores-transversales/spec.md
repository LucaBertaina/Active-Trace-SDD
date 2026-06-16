## ADDED Requirements

### Requirement: COORDINADOR/ADMIN visualiza monitor general de alumnos
El sistema SHALL mostrar una vista transversal de todos los alumnos del tenant con su estado de actividades (F2.7).

#### Scenario: Monitor general con filtros
- **WHEN** el COORDINADOR navega al monitor general
- **THEN** el sistema muestra una tabla con todos los alumnos del tenant
- **AND** los filtros disponibles son: materia, regional, comisión, búsqueda por nombre/alumno, estado de actividad, rango de fechas

#### Scenario: Aplicar filtros
- **WHEN** el COORDINADOR aplica uno o más filtros
- **THEN** el sistema actualiza la tabla con los resultados filtrados
- **AND** los parámetros de filtro se reflejan en la URL (query params)

#### Scenario: Limpiar filtros
- **WHEN** el COORDINADOR hace clic en "Limpiar filtros"
- **THEN** el sistema restablece todos los filtros a su valor por defecto
- **AND** recarga la tabla sin filtros

### Requirement: COORDINADOR/ADMIN exporta monitor
El sistema SHALL permitir exportar los datos del monitor (F2.7).

#### Scenario: Exportar monitor
- **WHEN** el COORDINADOR hace clic en "Exportar" 
- **THEN** el sistema descarga un archivo XLSX con los datos filtrados actuales

### Requirement: COORDINADOR/ADMIN usa monitor extendido con rango de fechas
El sistema SHALL extender el monitor general con filtro de rango de fechas para acotar el período de análisis (F2.9).

#### Scenario: Filtro por rango de fechas
- **WHEN** el COORDINADOR selecciona fecha desde y fecha hasta
- **THEN** el sistema acota los datos del monitor al período seleccionado
- **AND** la tabla se actualiza automáticamente
