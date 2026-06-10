## Context

Actualmente el sistema tiene:
- **Modelo `User`** con email cifrado, nombre, apellidos, roles JSONB, is_active, 2FA. Sin PII extendida (DNI, CUIL, CBU, etc.).
- **RBAC funcional** via `Rol`, `Permiso`, `RolPermiso` con resolución de permisos desde `User.roles` JSONB (GAP-1 de C-04).
- **`require_permission()`** que solo verifica membresía en set de permisos, sin soporte para alcance `propio` (GAP-2 de C-04).
- **Modelos `Carrera`, `Cohorte`, `Materia`** del catálogo académico (C-06), necesarios como contexto de asignación.

Este change extiende la identidad con PII y crea el modelo de asignación que vincula usuarios, roles y contexto académico con vigencia temporal. Es **fundacional** para todos los módulos que dependen de equipos docentes (C-08 en adelante) y liquidaciones (C-18).

## Goals / Non-Goals

**Goals:**
- Agregar PII cifrada (DNI, CUIL, CBU, alias) al modelo `User` siguiendo el mismo patrón AES-256 Fernet que `email`
- Agregar columnas de negocio: `banco`, `regional`, `legajo`, `legajo_profesional`, `facturador`, `estado` (enum Activo/Inactivo)
- Crear modelo `Asignacion` que vincula Usuario ↔ Rol ↔ Contexto académico con vigencia temporal
- Cerrar GAP-1: `resolve_effective_permissions()` resuelve permisos desde asignaciones vigentes en lugar de `User.roles` JSONB
- Cerrar GAP-2: `require_permission()` soporta verificación de alcance `propio` via callback de ownership
- Migración 005 que aplica ambos cambios de schema
- API REST completa para CRUD de usuarios con PII y gestión de asignaciones

**Non-Goals:**
- No se elimina el campo `User.roles` JSONB (se depreca pero se mantiene por compatibilidad con callers existentes)
- No se implementa UI frontend (corresponde a C-22/C-23)
- No se implementa asignación masiva ni clonado de equipos (C-08)
- No se implementa la relación de jerarquía (`responsable_id`) como árbol navegable
- No se implementa integración con Moodle para sincronizar usuarios

## Decisions

### D1 — Extender `User` vs crear `Usuario` separado
**Decisión**: Extender el modelo `User` existente agregando las nuevas columnas de PII.
**Alternativa considerada**: Crear una entidad `Usuario` separada con FK 1:1 a `User`.
**Por qué**: El modelo de datos (04_modelo_de_datos.md E4) define una sola entidad Usuario como identidad base. Separar en dos tablas agregaría complejidad de joins sin beneficio real: siempre que se necesita la identidad se necesitan también los datos personales. La tabla `user` ya es la identidad; extenderla es el camino natural.
**Consecuencia**: Migración 005 agrega columnas a `user`. El modelo ORM `User` crece pero se mantiene dentro del límite de 500 LOC.

### D2 — Enum `EstadoUsuario` vs `is_active` existente
**Decisión**: Agregar `estado` como enum `Activo/Inactivo` en el modelo `User`. `is_active` se depreca pero no se elimina.
**Alternativa considerada**: Reemplazar `is_active` directamente por el enum.
**Por qué**: El campo `is_active` es usado por `get_current_user()` y otras dependencias de C-03. Cambiarlo ahora rompería compatibilidad. Se depreca con comentario, y en un change futuro se elimina después de migrar todos los callers.
**Consecuencia**: Ambos campos coexisten temporalmente. La lógica nueva usa `estado`.

### D3 — Cifrado de PII con Fernet AES-256 existente
**Decisión**: Usar `encrypt_value()` / `decrypt_value()` de `app.core.security` para los nuevos campos PII (DNI, CUIL, CBU, alias_cbu).
**Por qué**: Es el mismo mecanismo ya probado para `email`. No requiere nueva infraestructura criptográfica. La misma clave `ENCRYPTION_KEY` protege todo.
**Consecuencia**: Los campos `dni`, `cuil`, `cbu`, `alias_cbu` se almacenan cifrados y se descifran al leer para usuarios autorizados.

### D4 — `Asignacion.rol` como FK a `Rol` (no enum hardcodeado)
**Decisión**: `rol_id` es FK UUID → `rol.id`, no un enum fijo en el modelo.
**Alternativa considerada**: Usar un enum `RolAsignacion` como sugiere el KB (E5: `rol: enum`).
**Por qué**: El catálogo de roles ya existe como entidad `Rol` (C-04) con `nombre` que coincide con los roles del dominio (ALUMNO, TUTOR, PROFESOR, etc.). Hacer FK mantiene la integridad referencial y permite que el catálogo sea administrable sin cambios de código. El KB usa "enum" como concepto de dominio, no necesariamente como tipo SQL.
**Consecuencia**: `Asignacion.rol_id` referencias a `rol.id`. Se agrega unique constraint por nombre en `Rol` (ya existe).

### D5 — Vigencia derivada (no almacenada)
**Decisión**: `estado_vigencia` es un campo derivado (Vigente/Vencida) calculado en tiempo de consulta comparando `desde`/`hasta` con la fecha actual. No se almacena en la tabla.
**Alternativa considerada**: Almacenar `estado_vigencia` como columna computada o actualizada por trigger.
**Por qué**: El KB (E5) dice explícitamente "derivado por fechas, no almacenado". Es información efímera que cambia con cada día que pasa. Almacenarla requeriría un job nocturno para actualizarla y agrega complejidad innecesaria.
**Consecuencia**: Cada query de asignaciones vigentes filtra por `desde <= today AND (hasta IS NULL OR hasta >= today)`. Se puede crear una vista o función DB si el rendimiento lo requiere.

### D6 — Cierre de GAP-1: resolución desde asignaciones
**Decisión**: `resolve_effective_permissions()` cambia su firma para aceptar `user_id: UUID` opcional además de `roles: list[str]`. Si se provee `user_id`, resuelve asignaciones vigentes → roles → permisos. Si solo se provee `roles`, usa el comportamiento legacy (fallback).
**Alternativa considerada**: Romper la API existente y forzar a todos los callers a usar `user_id`.
**Por qué**: Hay múltiples callers de C-04 (tests, servicios existentes) que todavía usan `roles` JSONB. Cambiarlos todos ahora rompería el código en producción. La resolución por `user_id` es el camino nuevo; el legacy se depreca.
**Consecuencia**: `CurrentUser` (schema auth) necesita un campo `id` adicional? Ya lo tiene. `get_current_user()` ya retorna `id`. El `require_permission()` debe pasar `current_user.id` a `resolve_effective_permissions()`.

### D7 — Cierre de GAP-2: alcance `propio` via callback
**Decisión**: `require_permission()` acepta un parámetro opcional `ownership_check: Callable[[uuid.UUID], bool] | None` que, cuando el permiso requerido tiene `alcance='propio'` en la matriz RolPermiso, se invoca con el `resource_owner_id` extraído del request para verificar que coincida con `current_user.id`.
**Alternativa considerada**: Hacer que cada endpoint verifique ownership manualmente después de `require_permission()`.
**Por qué**: Centralizar la lógica de alcance evita que cada endpoint implemente su propia y potencialmente inconsistente verificación. El callback es flexible (cada endpoint sabe cómo extraer el owner de su recurso) pero la semántica de "alcance propio" se decide en la matriz de permisos, no en el código.
**Consecuencia**: `require_permission()` ahora:
1. Resuelve asignaciones vigentes (via GAP-1)
2. Para cada permiso en la matriz RolPermiso, obtiene su `alcance`
3. Si el permiso requerido tiene alcance `propio`, invoca `ownership_check(resource_owner_id)`
4. Si `ownership_check` no se provee pero el alcance es `propio`, deniega (fail-closed)

### D8 — Permisos nuevos
**Decisión**: Se agregan los permisos `usuarios:gestionar` y `equipos:asignar` al catálogo (seed/migración). 
**Asignación**:
- `usuarios:gestionar` → ADMIN
- `equipos:asignar` → COORDINADOR, ADMIN
**Por qué**: La KB (06_funcionalidades.md F4.1, F4.3) define estas capacidades como exclusivas de ADMIN y COORDINADOR respectivamente.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Performance**: Resolver permisos desde asignaciones requiere joins (Asignacion → Rol → RolPermiso → Permiso) en cada request autenticado | El resultado se cachea en `request.state.permisos` (mismo patrón existente). Para requests subsiguientes en el mismo ciclo de vida no hay DB hit. |
| **Compatibilidad**: Cambiar `resolve_effective_permissions()` puede romper callers existentes | Se mantiene la firma legacy con `roles: list[str]` como parámetro opcional. Se depreca con `warnings.warn`. |
| **PII exposure**: Los campos cifrados se descifran para usuarios autorizados; un bug en permisos podría exponer PII | La descifrado ocurre SOLO en la capa de servicio, controlado por `require_permission("usuarios:gestionar")`. Los schemas de response exponen PII descifrada SOLO cuando el usuario tiene el permiso. |
| **Data consistency**: `is_active` y `estado` pueden desincronizarse temporalmente | La API de usuarios siempre setea ambos campos al mismo valor. En un change futuro se elimina `is_active`. |
| **Circular dependency**: `Asignacion.responsable_id` FK a `User` + `User` no depende de `Asignacion` | No hay circularidad: `User` no tiene FK a `Asignacion`. La relación es unidireccional. |
