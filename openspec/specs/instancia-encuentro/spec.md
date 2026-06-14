## ADDED Requirements

### Requirement: Listar instancias por materia o por slot

El sistema SHALL permitir listar instancias de encuentro filtradas por materia_id (para la vista general) o por slot_id (para la vista de detalle de un slot), con paginación. Las instancias soft-deleteadas NO SHALL aparecer.

#### Scenario: Listado de instancias por materia
- **WHEN** un COORDINADOR consulta instancias con materia_id="X"
- **THEN** el sistema retorna todas las instancias de esa materia, ordenadas por fecha ascendente, excluyendo soft-deleteadas

#### Scenario: Listado de instancias por slot
- **WHEN** un PROFESOR consulta instancias con slot_id="S1"
- **THEN** el sistema retorna solo las instancias pertenecientes a ese slot, ordenadas por fecha ascendente

### Requirement: Obtener instancia por ID

El sistema SHALL permitir obtener una instancia de encuentro por su UUID. SHALL retornar 404 si no existe o pertenece a otro tenant.

#### Scenario: Consulta exitosa de instancia existente
- **WHEN** un PROFESOR consulta una instancia existente con id="I1"
- **THEN** el sistema retorna la instancia con todos sus campos

#### Scenario: Consulta de instancia inexistente retorna 404
- **WHEN** un usuario consulta una instancia con id="inexistente"
- **THEN** el sistema retorna 404

### Requirement: Cambiar estado de instancia

El sistema SHALL permitir modificar el estado de una instancia de encuentro a "Realizado" o "Cancelado" (RN-14). El cambio de estado NO SHALL afectar al slot ni a otras instancias del mismo slot. Una vez "Cancelado", se SHALL poder cambiar a "Programado" (re-apertura). El sistema SHALL validar que el estado sea uno de los valores permitidos.

#### Scenario: Cambio de Programado a Realizado
- **WHEN** un PROFESOR cambia el estado de una instancia a "Realizado" y setea video_url="https://youtu.be/abc"
- **THEN** la instancia tiene estado="Realizado" y video_url="https://youtu.be/abc"

#### Scenario: Cambio de Programado a Cancelado
- **WHEN** un PROFESOR cambia el estado de una instancia a "Cancelado"
- **THEN** la instancia tiene estado="Cancelado", el slot y otras instancias no se modifican

#### Scenario: Re-apertura de instancia cancelada
- **WHEN** un PROFESOR cambia el estado de una instancia cancelada a "Programado"
- **THEN** la instancia tiene estado="Programado"

#### Scenario: Rechazo de estado inválido
- **WHEN** un PROFESOR intenta cambiar el estado a "Inexistente"
- **THEN** el sistema rechaza con error 422

### Requirement: Actualizar metadatos de instancia

El sistema SHALL permitir actualizar meet_url, video_url y comentario de una instancia de encuentro de forma independiente al estado.

#### Scenario: Actualización de comentario y meet_url
- **WHEN** un PROFESOR actualiza meet_url="https://meet.new/xyz" y comentario="Clase especial"
- **THEN** la instancia refleja los nuevos valores

### Requirement: Auditoría de modificación de instancia

El sistema SHALL registrar en AuditLog cada modificación de estado o metadatos de una instancia, indicando el campo y valor anterior/nuevo en `detalle`.

#### Scenario: Registro de auditoría al cambiar estado
- **WHEN** un PROFESOR cambia el estado de "Programado" a "Realizado"
- **THEN** el sistema crea un AuditLog con accion="ENCUENTRO_INSTANCIA_MODIFICAR" y detalle conteniendo {"campo": "estado", "desde": "Programado", "hasta": "Realizado"}

### Requirement: Permiso encuentros:gestionar en todos los endpoints

Todos los endpoints de instancia-encuentro SHALL requerir el permiso `encuentros:gestionar`. PROFESOR solo ve/edita instancias de sus propias materias (determinado por su sesión). COORDINADOR y ADMIN ven/editan todas las del tenant.

#### Scenario: PROFESOR no puede editar instancia de otra materia
- **WHEN** un PROFESOR con asignación solo en materia "A" intenta modificar una instancia de materia "B"
- **THEN** el sistema retorna 404 (la instancia no es visible para él)
