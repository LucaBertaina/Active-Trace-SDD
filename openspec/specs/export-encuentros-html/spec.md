## ADDED Requirements

### Requirement: Generar bloque HTML de encuentros

El sistema SHALL permitir a un usuario con permiso `encuentros:gestionar` generar un bloque HTML con el calendario de encuentros de una materia específica. El bloque SHALL incluir: título de la materia, tabla o lista con fecha, hora, título del encuentro, meet_url y video_url (si existe). Los encuentros SHALL ordenarse por fecha ascendente. El endpoint SHALL retornar `Content-Type: text/html`.

#### Scenario: Generación exitosa de bloque HTML
- **WHEN** un PROFESOR solicita el HTML de encuentros para materia_id="M1" que tiene 2 instancias (una con video_url, otra sin)
- **THEN** el sistema retorna texto HTML con una tabla que incluye ambas instancias, con el link al video en la que lo tiene

#### Scenario: Materia sin encuentros retorna HTML vacío
- **WHEN** un PROFESOR solicita el HTML para una materia sin encuentros
- **THEN** el sistema retorna texto HTML con el mensaje "No hay encuentros programados"

#### Scenario: Rechazo sin permiso encuentros:gestionar
- **WHEN** un ALUMNO intenta generar el HTML
- **THEN** el sistema rechaza con error 403

### Requirement: Auditoría de exportación HTML

El sistema SHALL registrar en AuditLog cada generación de bloque HTML.

#### Scenario: Registro de auditoría al exportar HTML
- **WHEN** un PROFESOR genera el bloque HTML para materia_id="M1"
- **THEN** el sistema crea un AuditLog con accion="ENCUENTRO_EXPORTAR_HTML" y detalle conteniendo {"materia_id": "M1"}
