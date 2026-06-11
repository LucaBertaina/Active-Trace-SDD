## ADDED Requirements

### Requirement: Exportación de equipo docente a .xlsx

El sistema SHALL proveer un endpoint `GET /api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}/exportar` que genera un archivo .xlsx descargable con todas las asignaciones del equipo.

#### Scenario: Exportación exitosa

- **WHEN** un COORDINADOR envía GET `/api/v1/equipos/{materia_id}/{carrera_id}/{cohorte_id}/exportar`
- **THEN** el sistema retorna un archivo .xlsx con:
  - Content-Type: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
  - Content-Disposition: `attachment; filename="equipo_{materia}_{carrera}_{cohorte}.xlsx"`
  - Una hoja "Equipo Docente" con columnas: Docente, Rol, Materia, Carrera, Cohorte, Comisiones, Desde, Hasta, Estado
  - Una fila por cada asignación del equipo

#### Scenario: Exportación incluye datos del usuario (nombre)

- **WHEN** se exporta un equipo con asignaciones
- **THEN** cada fila incluye el nombre del docente (resuelto desde `usuario_id`) en la columna "Docente"

#### Scenario: Exportación de equipo vacío retorna .xlsx sin filas de datos

- **WHEN** el equipo no tiene asignaciones
- **THEN** el sistema retorna un .xlsx con solo la fila de encabezados

#### Scenario: Exportación requiere permiso equipos:ver

- **WHEN** un usuario sin permiso `equipos:ver` envía GET
- **THEN** el sistema retorna 403 Forbidden

#### Scenario: Formato del archivo es .xlsx válido

- **WHEN** se descarga el archivo exportado
- **THEN** el archivo es un workbook .xlsx válido (puede abrirse en Excel) con formato de encabezados en negrita
