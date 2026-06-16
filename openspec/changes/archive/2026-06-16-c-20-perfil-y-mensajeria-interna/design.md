## Context

Actualmente el sistema no expone ningún endpoint para que un usuario vea o edite su propio perfil. Los datos de `User` (nombre, apellidos, email, PII, datos bancarios, legajo) solo son gestionables por usuarios con permiso `usuarios:gestionar` a través del CRUD de usuarios existente en C-07. Tampoco existe mensajería interna entre usuarios del sistema — la única comunicación saliente son los emails a alumnos (C-12).

Este change agrega dos capacidades nuevas: perfil propio (F11.1) y mensajería interna entre usuarios (F3.4 / F11.2 / FL-10). El cierre de sesión (F11.3) ya está cubierto por `POST /api/v1/auth/logout` de C-03.

**Estado actual relevante:**
- Modelo `User` con todos los campos necesarios (nombre, apellidos, banco, cbu, alias_cbu, regional, email, legajo, legajo_profesional, cuil, facturador, estado).
- PII se cifra con Fernet AES-256 via `encrypt_value()` / `decrypt_value()` en `usuario_service.py`.
- Permisos `perfil:ver`, `perfil:editar`, `mensajeria:ver`, `mensajeria:enviar` NO existen — hay que crearlos en BD y seed.
- Códigos `AUDIT_PERFIL_MODIFICAR` y `AUDIT_MENSAJE_ENVIAR` NO existen — hay que agregarlos.
- `GET /api/v1/auth/logout` ya existe y funciona para cierre de sesión.

## Goals / Non-Goals

**Goals:**
- Perfil propio: GET y PUT para que cualquier usuario autenticado vea/edite sus datos.
- Protección de CUIL como solo lectura (no editable por el usuario).
- Descifrado de PII solo para el propio titular del perfil.
- Mensajería interna: HiloMensaje + Mensaje, endpoints CRUD básicos, bandeja de entrada por usuario.
- Permisos `perfil:ver`, `perfil:editar`, `mensajeria:ver`, `mensajeria:enviar`.
- Códigos de auditoría para modificación de perfil y envío de mensajes.

**Non-Goals:**
- Notificaciones push ni email al recibir un mensaje (solo in-app para MVP).
- Adjuntos en mensajes (solo texto plano).
- Lectura de mensajes del sistema o avisos en la bandeja (eso es F3.5 / C-XX futuro).
- Eliminación de hilos o mensajes (soft delete sí aplica, pero no hay endpoint de borrado).
- Frontend de perfil o bandeja (eso va en C-21 frontend-shell-y-auth).

## Decisions

### D1. Modelo de mensajería: HiloMensaje + Mensaje
- **Decisión**: Usar dos entidades: `HiloMensaje` (thread) y `Mensaje` (message dentro del thread).
- **Alternativa considerada**: Solo `Mensaje` con `thread_id` como UUID simple sin entidad separada.
- **Razón**: `HiloMensaje` permite almacenar `asunto` (subject) y la lista de participantes del hilo, que son atributos del hilo, no de cada mensaje. Esto simplifica la bandeja de entrada (listar hilos con último mensaje) y evita duplicar el asunto en cada mensaje. Es el patrón estándar de inbox.

### D2. Participantes del hilo: JSONB array de UUIDs
- **Decisión**: Almacenar `participantes` como `list[uuid.UUID]` en columna JSONB en `HiloMensaje`.
- **Alternativa considerada**: Tabla intermedia `HiloParticipante` (hilo_id, usuario_id).
- **Razón**: Para MVP no necesitamos consultas complejas sobre participantes (no buscamos "todos los hilos donde participa X" con joins pesados). El array JSONB es más simple, una sola query, y PostgreSQL soporta `@>` (contains) sobre arrays JSONB para filtrar. Si en el futuro se necesita escalar, se migra a tabla intermedia.

### D3. Notificaciones: solo in-app (sin push ni email)
- **Decisión**: No hay notificaciones externas. El usuario ve los mensajes cuando entra al sistema y consulta su bandeja.
- **Alternativa considerada**: WebSockets, email notification, push.
- **Razón**: Es un MVP de mensajería interna. El flujo FL-10 describe que "el destinatario accede a su inbox y ve los hilos activos". No hay requerimiento de notificación push. Se puede agregar después.

### D4. Cifrado de mensajes: NO cifrar
- **Decisión**: Los mensajes NO llevan PII (son comunicación interna entre usuarios del sistema), no se cifran.
- **Razón**: Los mensajes no contienen datos sensibles como DNI, CBU, etc. Solo texto de comunicación interna. Cifrarlos agregaría complejidad sin beneficio de seguridad justificado.

### D5. CUIL como solo lectura en perfil propio
- **Decisión**: `cuil` es el único campo del perfil que NO se puede modificar via `PUT /api/v1/perfil`.
- **Razón**: El CUIL es un identificador fiscal que, si se modifica, puede tener implicancias contables/fiscales. Solo ADMIN con `usuarios:gestionar` puede modificarlo via el CRUD de usuarios (C-07).

### D6. Nuevo router `perfil.py` separado de `usuarios.py`
- **Decisión**: Crear un router específico `backend/app/api/v1/routers/perfil.py` para los endpoints de perfil, y otro `backend/app/api/v1/routers/inbox.py` para mensajería.
- **Razón**: Los endpoints de perfil tienen permisos distintos (`perfil:ver`, `perfil:editar`) vs los de usuarios (`usuarios:gestionar`). Separarlos evita mezclar lógica y mantiene <500 LOC por archivo.

### D7. Nuevos servicios `perfil_service.py` e `inbox_service.py`
- **Decisión**: Crear servicios dedicados en vez de agregar lógica a `usuario_service.py`.
- **Razón**: El perfil propio tiene reglas distintas (PII se descifra solo para el titular, CUIL es solo lectura). La mensajería es un dominio completamente nuevo. Separar mantiene cohesión y evita que `usuario_service.py` crezca >500 LOC.

## Risks / Trade-offs

- **[Risk] PII expuesta en respuesta de perfil**: El endpoint `GET /api/v1/perfil` devuelve PII descifrada (CBU, alias, DNI) al usuario autenticado.
  → **Mitigación**: Esto es deliberado y deseado — el usuario debe ver sus propios datos. El endpoint requiere `perfil:ver` que se asigna a todos los usuarios autenticados. No hay riesgo de fuga a terceros porque el dato siempre es del propio solicitante.
- **[Risk] JSONB de participantes sin indexación**: Si un usuario participa en cientos de hilos, la consulta `WHERE participantes @> [user_id]` puede ser lenta.
  → **Mitigación**: Agregar un índice GIN sobre `participantes` JSONB. Para el volumen esperado (decenas, no miles de hilos por usuario), no será un problema. Si escala, se migra a tabla intermedia.
- **[Trade-off] Sin tabla de participantes**: No podemos hacer joins directos para traer nombre de participantes en la misma query.
  → **Mitigación**: Resolver nombres de participantes en la capa de servicio con N+1 queries (máximo 2-3 participantes por hilo). Si el volumen crece, se agrega eager loading o tabla intermedia.
- **[Risk] Creación de hilo entre usuarios que no existen**: `POST /api/v1/inbox` recibe `participantes` como lista de UUIDs. Si se pasa un UUID inexistente, el hilo se crea con un participante fantasma.
  → **Mitigación**: El servicio debe validar que todos los UUIDs de participantes existan en la tabla `user` antes de crear el hilo.
