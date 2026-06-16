# mensajeria-interna Specification

## Purpose
TBD - created by archiving change c-20-perfil-y-mensajeria-interna. Update Purpose after archive.
## Requirements
### Requirement: El modelo de datos incluye HiloMensaje y Mensaje

El sistema SHALL mantener dos entidades de datos para la mensajería interna:
- `HiloMensaje`: id, tenant_id, asunto, participantes (JSONB array de UUIDs), created_at.
- `Mensaje`: id, tenant_id, hilo_id (FK → HiloMensaje), remitente_id (FK → user), contenido (Text), leido_at (nullable datetime), created_at.

Ambas entidades SHALL heredar `TimeStampedMixin` (UUID PK, created_at, updated_at, deleted_at) y `TenantScopedMixin` (tenant_id).

#### Scenario: HiloMensaje tiene los campos requeridos
- **WHEN** se crea un HiloMensaje
- **THEN** tiene id UUID, tenant_id, asunto string, participantes JSONB array, created_at timestamp

#### Scenario: Mensaje tiene los campos requeridos
- **WHEN** se crea un Mensaje
- **THEN** tiene id UUID, tenant_id, hilo_id FK, remitente_id FK, contenido text, leido_at nullable, created_at timestamp

### Requirement: Usuario puede listar sus hilos de mensajes (inbox)

El sistema SHALL exponer `GET /api/v1/inbox` que devuelva los hilos en los que el usuario autenticado es participante. Cada hilo incluye: id, asunto, cantidad de mensajes, fecha del último mensaje, remitente del último mensaje.

#### Scenario: Listar inbox devuelve hilos del usuario
- **WHEN** un usuario autenticado hace GET /api/v1/inbox
- **THEN** el sistema devuelve 200 OK con una lista de hilos donde el usuario es participante
- **AND** cada hilo incluye id, asunto, cantidad de mensajes, último mensaje fecha y remitente

#### Scenario: Inbox vacío devuelve lista vacía
- **WHEN** un usuario autenticado sin mensajes hace GET /api/v1/inbox
- **THEN** el sistema devuelve 200 OK con una lista vacía `[]`

#### Scenario: Inbox requiere autenticación
- **WHEN** un usuario no autenticado hace GET /api/v1/inbox
- **THEN** el sistema devuelve 401 Unauthorized

#### Scenario: Inbox requiere permiso mensajeria:ver
- **WHEN** un usuario autenticado sin permiso `mensajeria:ver` hace GET /api/v1/inbox
- **THEN** el sistema devuelve 403 Forbidden

### Requirement: Usuario puede leer un hilo específico

El sistema SHALL exponer `GET /api/v1/inbox/{id}` que devuelva los mensajes de un hilo específico, ordenados por created_at ascendente. Incluye: id del hilo, asunto, participantes (con nombre), y lista de mensajes (id, remitente_id, contenido, created_at, leido_at).

#### Scenario: Leer hilo devuelve mensajes ordenados
- **WHEN** un usuario autenticado hace GET /api/v1/inbox/{id} de un hilo donde participa
- **THEN** el sistema devuelve 200 OK con los datos del hilo y sus mensajes ordenados por created_at ASC

#### Scenario: Leer hilo marca mensajes como leídos
- **WHEN** un usuario autenticado hace GET /api/v1/inbox/{id}
- **THEN** todos los mensajes del hilo con `leido_at IS NULL` y `remitente_id != current_user.id` se actualizan con `leido_at = now()`

#### Scenario: No puede leer hilo ajeno
- **WHEN** un usuario autenticado hace GET /api/v1/inbox/{id} de un hilo donde NO participa
- **THEN** el sistema devuelve 403 Forbidden

#### Scenario: Leer hilo requiere autenticación
- **WHEN** un usuario no autenticado hace GET /api/v1/inbox/{id}
- **THEN** el sistema devuelve 401 Unauthorized

### Requirement: Usuario puede crear un nuevo hilo con mensaje

El sistema SHALL exponer `POST /api/v1/inbox` que permita crear un nuevo hilo con un mensaje inicial. El body incluye: asunto, participantes (lista de UUIDs de destinatarios, mínimo 1), contenido (texto del primer mensaje).

#### Scenario: Crear hilo con mensaje inicial
- **WHEN** un usuario autenticado hace POST /api/v1/inbox con body `{"asunto": "Consulta", "participantes": ["uuid-destino"], "contenido": "Hola, ¿cómo estás?"}`
- **THEN** el sistema devuelve 201 Created con los datos del nuevo hilo
- **AND** se crea un HiloMensaje con asunto y participantes (incluyendo al remitente)
- **AND** se crea un Mensaje con el contenido y remitente_id = current_user.id
- **AND** se registra un audit log con acción `MENSAJE_ENVIAR`

#### Scenario: Crear hilo requiere al menos un participante
- **WHEN** un usuario autenticado hace POST /api/v1/inbox con body `{"asunto": "Test", "participantes": [], "contenido": "vacio"}`
- **THEN** el sistema devuelve 422 Unprocessable Entity

#### Scenario: Crear hilo requiere autenticación
- **WHEN** un usuario no autenticado hace POST /api/v1/inbox
- **THEN** el sistema devuelve 401 Unauthorized

#### Scenario: Crear hilo requiere permiso mensajeria:enviar
- **WHEN** un usuario autenticado sin permiso `mensajeria:enviar` hace POST /api/v1/inbox
- **THEN** el sistema devuelve 403 Forbidden

#### Scenario: Validar que participantes existen
- **WHEN** un usuario autenticado hace POST /api/v1/inbox con un UUID de participante que no existe en la tabla user
- **THEN** el sistema devuelve 422 Unprocessable Entity con mensaje de participante inválido

### Requirement: Usuario puede responder a un hilo existente

El sistema SHALL exponer `POST /api/v1/inbox/{id}/responder` que agregue un nuevo mensaje a un hilo existente donde el usuario sea participante.

#### Scenario: Responder a hilo agrega mensaje
- **WHEN** un usuario autenticado hace POST /api/v1/inbox/{id}/responder con body `{"contenido": "Gracias por tu respuesta"}`
- **THEN** el sistema devuelve 201 Created con los datos del nuevo mensaje
- **AND** el mensaje se agrega al hilo existente
- **AND** se registra un audit log con acción `MENSAJE_ENVIAR`

#### Scenario: No puede responder a hilo ajeno
- **WHEN** un usuario autenticado hace POST /api/v1/inbox/{id}/responder de un hilo donde NO participa
- **THEN** el sistema devuelve 403 Forbidden

#### Scenario: Responder requiere autenticación
- **WHEN** un usuario no autenticado hace POST /api/v1/inbox/{id}/responder
- **THEN** el sistema devuelve 401 Unauthorized

#### Scenario: Responder requiere permiso mensajeria:enviar
- **WHEN** un usuario autenticado sin permiso `mensajeria:enviar` hace POST /api/v1/inbox/{id}/responder
- **THEN** el sistema devuelve 403 Forbidden

