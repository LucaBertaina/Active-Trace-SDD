## Why

Los usuarios del sistema no tienen forma de ver ni editar su propio perfil (nombre, datos bancarios, legajo, etc.), ni cuentan con una bandeja de mensajería interna entre usuarios del sistema. Esto obliga a que cualquier cambio de datos personales o comunicación entre docentes/coordinación se maneje por canales externos (email, teléfono), perdiendo trazabilidad y eficiencia. Además, el cierre de sesión ya existe pero no está expuesto desde el perfil del usuario.

## What Changes

- **Nuevo endpoint `GET /api/v1/perfil`**: cualquier usuario autenticado puede ver su propio perfil completo, incluyendo PII descifrada para sí mismo.
- **Nuevo endpoint `PUT /api/v1/perfil`**: cualquier usuario autenticado puede modificar sus campos editables (nombre, apellidos, banco, CBU, alias_CBU, regional, email, legajo, legajo_profesional, facturador). CUIL es solo lectura.
- **Nuevo modelo de datos**: `HiloMensaje` y `Mensaje` para soportar mensajería interna entre usuarios.
- **Nuevos endpoints de mensajería**: `GET /api/v1/inbox` (listar hilos), `GET /api/v1/inbox/{id}` (leer hilo), `POST /api/v1/inbox` (crear hilo con primer mensaje), `POST /api/v1/inbox/{id}/responder` (responder a un hilo existente).
- **Nuevos permisos**: `perfil:ver`, `perfil:editar`, `mensajeria:ver`, `mensajeria:enviar`.
- **Nuevos códigos de auditoría**: `AUDIT_PERFIL_MODIFICAR`, `AUDIT_MENSAJE_ENVIAR`.
- **Cierre de sesión**: reusar `POST /api/v1/auth/logout` existente — sin cambios.

## Capabilities

### New Capabilities
- `perfil-usuario`: Visualización y edición del perfil propio del usuario autenticado. Incluye descifrado de PII para el propio titular y protección de CUIL como solo lectura.
- `mensajeria-interna`: Sistema de mensajería entre usuarios registrados, con hilos conversacionales (HiloMensaje + Mensaje), bandeja de entrada, respuesta dentro de hilos y creación de nuevos hilos.

### Modified Capabilities
*(Ninguna — no existen specs previas para perfil ni mensajería.)*

## Impact

- **Backend**: modelos nuevos (`HiloMensaje`, `Mensaje`), migración Alembic, schemas Pydantic, repositorios, servicios, endpoints en nuevo router `perfil.py` y `inbox.py`, permisos en seed, códigos de auditoría.
- **Frontend**: (futuro C-21 o posterior) componentes de perfil y bandeja de mensajes.
- **Dependencias**: C-07 (Usuario, Asignacion) ya completado.
