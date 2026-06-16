## ADDED Requirements

### Requirement: COORDINADOR/ADMIN visualiza encuentros del tenant
El sistema SHALL mostrar una vista transversal de todos los encuentros del tenant (F6.5).

#### Scenario: Vista de encuentros con filtros
- **WHEN** el COORDINADOR navega a la vista de encuentros
- **THEN** el sistema muestra tabla paginada con: materia, docente, fecha, horario, título, estado, enlace
- **AND** los filtros permiten buscar por: materia, docente, rango de fechas, estado

#### Scenario: Ver detalle de encuentro
- **WHEN** el COORDINADOR hace clic en una fila de encuentro
- **THEN** el sistema muestra un panel con detalle completo: enlace de videoconferencia, grabación, comentario interno, estado

#### Scenario: Error al cargar encuentros
- **WHEN** la API responde con error
- **THEN** el sistema muestra mensaje de error con opción de reintentar
