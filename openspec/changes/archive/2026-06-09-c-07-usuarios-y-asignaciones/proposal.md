## Why

El sistema necesita gestionar **identidades completas del equipo docente** (nombre, DNI, CUIL, CBU, datos bancarios) para habilitar liquidaciones de honorarios (C-18) y la trazabilidad de asignaciones académicas. Actualmente el modelo `User` solo almacena email, nombre y apellidos — no tiene los campos de PII que exige el dominio. Además, los roles se almacenan como JSONB directo en `User` (legado de C-03/C-04), pero el modelo de dominio requiere que los roles se resuelvan a través de **Asignaciones** con contexto académico (materia, carrera, cohorte, comisión) y **vigencia temporal** (03_actores_y_roles.md §5). Este change cierra los **GAP-1 y GAP-2** de C-04: la resolución de permisos debe usar asignaciones vigentes en lugar de `roles` JSONB, y el `require_permission()` debe soportar alcance `propio` para permisos con ownership de datos.

## What Changes

1. **Extender modelo `User`** con PII cifrada (AES-256 Fernet):
   - `dni`, `cuil`, `cbu`, `alias_cbu` — todos cifrados
   - `banco` — texto plano
   - `regional` — texto plano nullable
   - `legajo` — texto nullable (atributo de negocio, NO identificador)
   - `legajo_profesional` — texto nullable
   - `facturador` — boolean
   - `estado` — enum `Activo/Inactivo` (convive con `is_active` existente; `estado` es el de negocio, `is_active` se depreca a favor de `estado`)

2. **Nuevo modelo `Asignacion`** — vincula Usuario ↔ Rol ↔ Contexto académico:
   - `id`, `tenant_id`, `usuario_id`, `rol_id`, `materia_id` (nullable), `carrera_id` (nullable), `cohorte_id` (nullable), `comisiones` (text[]), `responsable_id` (nullable), `desde`, `hasta` (nullable), soft delete
   - Vigencia derivada por fechas (no almacenada)

3. **Migración 005 Alembic**:
   - `ALTER TABLE "user" ADD COLUMN` para PII
   - `CREATE TABLE "asignacion"` con FKs y constraints

4. **Cerrar GAP-1 (C-04)**: `resolve_effective_permissions()` ahora recibe `user_id: UUID`, busca asignaciones vigentes del usuario, resuelve roles desde `Rol` via `RolPermisoRepository`, y obtiene permisos efectivos. Se mantiene compatibilidad hacia atrás con la firma actual (roles: list[str]) como fallback.

5. **Cerrar GAP-2 (C-04)**: `require_permission()` soporta `alcance='propio'` inyectando un callback opcional de verificación de ownership que el endpoint puede proveer.

6. **API REST**:
   - `GET/POST /api/v1/admin/usuarios` — listar/crear usuarios
   - `GET/PATCH/DELETE /api/v1/admin/usuarios/{id}` — obtener/actualizar/desactivar usuario
   - `POST /api/v1/admin/usuarios/{id}/asignaciones` — crear asignación
   - `GET /api/v1/admin/usuarios/{id}/asignaciones` — listar asignaciones de un usuario
   - `GET /api/v1/asignaciones` — listar todas las asignaciones (COORDINADOR/ADMIN)
   - `PATCH/DELETE /api/v1/asignaciones/{id}` — actualizar/eliminar asignación

7. **Deprecación del campo `User.roles`** (JSONB): se mantiene por compatibilidad pero se recomienda no usarlo para lógica de autorización nueva. Los nuevos endpoints de permisos se resuelven vía Asignación.

## Capabilities

### New Capabilities
- `user-pii-crud`: ABM de usuarios con datos personales cifrados (ADMIN, permiso `usuarios:gestionar`)
- `asignacion-management`: Gestión de asignaciones Usuario ↔ Rol ↔ Contexto académico (COORDINADOR/ADMIN, permiso `equipos:asignar`)
- `permission-resolution-v2`: Resolución de permisos efectivos desde asignaciones vigentes (cierra GAP-1)
- `scope-enforcement`: Verificación de alcance `propio` en permisos (cierra GAP-2)

### Modified Capabilities
- *(ninguna — no hay specs existentes en `openspec/specs/` que modificar)*

## Impact

- **Backend**: nuevo modelo `Asignacion` + migración 005; modificación de `User` (PII columns); modificación de `permiso_service.py` (GAP-1); modificación de `dependencies.py` (GAP-2); nuevo router `usuarios.py` + `asignaciones.py`; nuevos schemas Pydantic; nuevos repositories; nuevos services
- **Auth/RBAC**: el permiso `equipos:asignar` debe existir en el catálogo; se requiere `usuarios:gestionar` para CRUD de usuarios; la resolución de permisos cambia de `roles` JSONB a asignaciones vigentes
- **Cifrado**: los nuevos campos PII usan el mismo Fernet AES-256 que `User.email`
- **Base de datos**: nueva tabla `asignacion` + columnas en `user`; FKs a `rol`, `materia`, `carrera`, `cohorte`, `user`
- **Tests**: ~40-50 tests nuevos (models, repositories, services, schemas, routers, migration, permission resolution)
- **Governance level**: **CRÍTICO** — auth, multi-tenancy, PII data. Requiere revisión de decisiones.
