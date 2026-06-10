## Context

activia-trace tiene autenticación implementada (C-03): JWT con refresh rotation, 2FA TOTP, rate limiting. El middleware `get_current_user` resuelve la identidad desde el token y retorna un `CurrentUser(roles: list[str])`. **Pero no existe autorización:** cualquier usuario autenticado puede invocar cualquier endpoint.

El modelo `User` tiene un campo `roles: JSONB` con strings como `["profesor"]`. Estos roles se incluyen en el JWT y se usan solo informativamente. Desde C-07 se planea reemplazar `User.roles` JSONB con un modelo `Asignacion` con vigencia temporal, pero mientras tanto, el sistema necesita un sistema de permisos funcional.

**Stack actual relevante:**
- FastAPI async + SQLAlchemy 2.0 async + PostgreSQL
- `BaseRepository` con tenant scope, soft delete, UUID PKs
- `TenantScopedMixin` y `TimeStampedMixin` para modelos
- `core/dependencies.py` con `get_db`, `get_tenant_context`, `get_current_user`
- Pydantic v2 con `extra='forbid'` en todos los schemas
- Models sin `tenant_id`: `Tenant` (raíz), `RefreshToken`, `RecoveryToken`
- Los archivos tienen límite de ≤500 LOC

## Goals / Non-Goals

**Goals:**
- Modelos `Rol`, `Permiso`, `RolPermiso` con catálogo seed (7 roles, matriz completa de §3.3)
- Los modelos son **globales** (sin `tenant_id`) — el catálogo de permisos es shared, todos los tenants comparten la misma matriz
- Función `resolve_effective_permissions()`: dado un `list[str]` de nombres de rol, retorna la unión de permisos desde `RolPermiso`
- Dependency factory `require_permission("modulo:accion")` que: (1) obtiene `CurrentUser` via `get_current_user`, (2) resuelve sus permisos efectivos, (3) verifica que el permiso requerido esté en la lista. Si no → 403.
- El campo `alcance` en `RolPermiso` (`propio` | `global`) se persiste como metadata pero NO se enforcea aún
- CRUD de solo lectura para el catálogo: `GET /api/v1/roles`, `GET /api/v1/permisos`, `GET /api/v1/roles/{id}/permisos`
- Alembic Migración 003 con seed data exacta de `03_actores_y_roles.md` §3.3
- Tests: permiso requerido → 200, sin permiso → 403, unión de roles, permiso `(propio)` vs global

**Non-Goals:**
- Reemplazar `User.roles` JSONB con `Asignacion` (C-07)
- Enforcear alcance `propio` vs `global` (C-07, cuando exista el concepto de "propio")
- CRUD de escritura del catálogo (POST/PUT/DELETE para roles/permisos — cambio futuro)
- Cache distribuido de permisos (Redis/Memcached — la resolución por request es suficientemente rápida para MVP)
- Impersonación (C-05 audit-log)
- Rate limiting en endpoints de roles (solo lectura, sin riesgo de abuso significativo)
- Permisos por materia/comisión (alcance contextual — C-07)

## Decisions

### D1 — Modelos globales (sin tenant_id)

**Problema:** ¿El catálogo de roles y permisos debe ser por-tenant o global?

**Decisión:** Global. Todos los tenants comparten la misma matriz de roles y permisos. La razón es que los roles del dominio (ALUMNO, PROFESOR, ADMIN, etc.) representan funciones universales del sistema, no configuraciones institucionales.

**Alternativa considerada:** catálogo por-tenant — permitiría que cada institución personalice su matriz. Se descarta porque:
- Complejidad innecesaria para MVP: habría que seedar N tenants con la misma matriz
- La matriz está definida en la KB como fixed para todo el sistema
- Si en el futuro un tenant necesita permisos especiales, se puede migrar a multi-tenant añadiendo `tenant_id` nullable con fallback al global

**Implicación:** `Rol`, `Permiso` y `RolPermiso` NO heredan de `TenantScopedMixin`. No tienen `tenant_id`. El repositorio `BaseRepository` con tenant scope no debe usarse directamente — se crean repos específicos sin filtro de tenant.

### D2 — Formato del permiso: `modulo:accion` como dos columnas + código compuesto

**Problema:** La KB define permisos como `modulo:accion` (e.g., `calificaciones:importar`). ¿Se almacena como un string único o como columnas separadas?

**Decisión:** Ambos:
- `codigo: str` — el identificador completo `"modulo:accion"` para lookup rápido y la dependency factory
- `modulo: str` — el módulo (e.g., `"calificaciones"`) para agrupación en UI
- `accion: str` — la acción (e.g., `"importar"`) para claridad

Esto permite búsquedas por `codigo` (exacto, para el guard) y filtrado por `modulo` (para UIs de administración).

**Alternativa considerada:** solo `codigo` como string único parseable — más simple pero obliga a hacer split() para agrupar por módulo. Las tres columnas no agregan overhead significativo y mejoran la queryabilidad.

### D3 — Resolución de permisos: lookup por request con cache en memoria

**Problema:** ¿Cómo y cuándo se resuelven los permisos efectivos del usuario?

**Decisión:** Resolución server-side en cada request, cacheada en un `dict` local (por request):
1. `get_current_user` retorna `CurrentUser(roles=["profesor", "coordinador"])`
2. `require_permission("calificaciones:importar")` llama a `resolve_effective_permissions(db, current_user.roles)`
3. `resolve_effective_permissions` hace una query a `RolPermiso`:
   ```sql
   SELECT p.codigo
   FROM rol_permiso rp
   JOIN permiso p ON p.id = rp.permiso_id
   JOIN rol r ON r.id = rp.rol_id
   WHERE r.nombre IN ('PROFESOR', 'COORDINADOR')
     AND r.is_active = true
     AND p.is_active = true
   ```
4. El resultado se cachea en un diccionario local del request (FastAPI `request.state`) para evitar queries repetidas si hay múltiples guards en el mismo request
5. `check_permission(permiso_codigo, permisos_efectivos) → bool` verifica membresía

**Caché por request:** se usa `request.state.permisos` para almacenar el resultado. Esto evita múltiples queries al mismo `RolPermiso` dentro del mismo request sin necesidad de cache distribuido.

**Alternativa considerada:** incluir permisos en el JWT — desestimada porque:
- Los permisos son difíciles de revocar (el token sigue siendo válido hasta que expira)
- Aumenta el tamaño del JWT innecesariamente
- Rompe el principio de fail-closed: si modificás la matriz, los tokens existentes llevarían permisos stale

**Alternativa considerada:** cache Redis con TTL — buena idea para producción pero overkill para MVP. La query a `RolPermiso` es simple (dos JOINs con índices) y el número de roles por usuario es pequeño (1-3 típicamente).

### D4 — `require_permission` como dependency factory

**Decisión:**

```python
def require_permission(permiso_codigo: str) -> Callable:
    """FastAPI dependency factory.

    Uso::

        @router.get("/calificaciones")
        async def listar(
            _: None = Depends(require_permission("calificaciones:ver")),
            ...
        )
    """
    async def _checker(
        current_user: CurrentUser = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        request: Request = ...,
    ) -> None:
        permisos = await resolve_effective_permissions(db, current_user.roles, request)
        if permiso_codigo not in permisos:
            raise HTTPException(status_code=403, detail="Forbidden")
    return _checker
```

**Por qué factory y no decorador:**
- Consistencia con el patrón de FastAPI (dependencies, no decorators)
- Las dependencies pueden ser combinadas, condicionales y overrideables en tests
- Fácil de extender en C-07: la factory puede aceptar un `user_id` opcional y resolver desde `Asignacion`

### D5 — `alcance` como metadata preparada para C-07

**Decisión:** `RolPermiso.alcance` es un `String(10)` con check constraint: `'propio'` o `'global'`.

- **`global`**: el permiso se aplica globalmente (e.g., `ADMIN` tiene `usuarios:gestionar` global)
- **`propio`**: el permiso está acotado a los propios datos del usuario (e.g., `PROFESOR` tiene `calificaciones:importar` pero solo sobre sus comisiones)

En C-04 solo se almacena y se incluye en responses. No hay lógica de enforcement. Esto permite que el seed data tenga el alcance correcto desde el día 1 y que C-07 implemente la verificación de "propiedad" usando el modelo `Asignacion`.

### D6 — Seed data: fuente de verdad es `03_actores_y_roles.md` §3.3

**Decisión:** La matriz de §3.3 se traduce a datos exactos. Cada `✅` → permiso `global`. Cada `✅ (propio)` → permiso `propio`. Cada `—` → no se inserta.

Los permisos se nombran siguiendo la convención `modulo:accion` en inglés (para consistencia con la KB y el código). Ejemplos:
- `calificaciones:importar` → "Importar calificaciones"
- `atrasados:ver` → "Ver alumnos atrasados"
- `comunicacion:enviar` → "Enviar comunicaciones a alumnos"
- `comunicacion:aprobar` → "Aprobar comunicaciones masivas"
- `encuentros:gestionar` → "Gestionar encuentros"
- `guardias:registrar` → "Registrar guardias"
- `tareas:gestionar` → "Gestionar tareas internas"
- `avisos:publicar` → "Publicar avisos"
- `equipos:asignar` → "Gestionar equipos docentes"
- `estructura:gestionar` → "Gestionar estructura académica"
- `usuarios:gestionar` → "Gestionar usuarios del tenant"
- `auditoria:ver` → "Ver auditoría"
- `liquidaciones:grilla` → "Operar grilla salarial"
- `liquidaciones:calcular` → "Calcular/cerrar liquidaciones"
- `liquidaciones:facturas` → "Gestionar facturas"
- `tenant:configurar` → "Configurar el tenant"
- `estado:ver` → "Ver estado académico propio"
- `evaluaciones:reservar` → "Reservar instancia de evaluación"
- `avisos:confirmar` → "Confirmar avisos (acknowledgment)"

El rol NEXO de §3.3 no aparece en la matriz. Según PA-25 (pregunta abierta en la KB), su semántica no está definida. Por ahora se crea el rol en seed pero **sin permisos asociados**. Se actualizará cuando PA-25 se resuelva.

### D7 — Permiso `(propio)` en seed: todos se insertan con `alcance` correcto

Aunque no se enforcee en C-04, los permisos `(propio)` se seedean con `alcance='propio'` para que el dato sea correcto desde el día 1. El guard `require_permission` chequea solo `codigo`, ignorando `alcance`. C-07 agregará la verificación contextual.

## Risks / Trade-offs

- **[R1] Catálogo global shared**: si dos tenants necesitan matrices distintas, no hay forma de personalizar hoy.
  → **Mitigación**: si ocurre, agregar `tenant_id` nullable a `RolPermiso` con fallback al registro global. El guard resuelve primero los específicos del tenant, luego los globales. Esta migración es backward-compatible.

- **[R2] `User.roles` JSONB como fuente de verdad**: C-04 lee roles desde el JSONB en `User`. Si alguien modifica la DB directamente o hay un bug, los permisos pueden ser inconsistentes.
  → **Mitigación**: es un riesgo aceptado y temporal. C-07 reemplaza esto con `Asignacion` con vigencia y FK reales.

- **[R3] Query N+1 potencial**: si un request tiene múltiples endpoints que usan `require_permission` con distintos permisos, cada uno hace su propia resolución.
  → **Mitigación**: el caché en `request.state.permisos` garantiza una sola query por request. El guard siempre usa la función que cachea.

- **[R4] Seed data out of sync**: si se modifica la KB §3.3 pero no se actualiza el seed, la matriz deployada queda desactualizada.
  → **Mitigación**: agregar test que compare el seed contra la matriz documentada (test de integridad). Si falla, el CI lo detecta.

- **[R5] NEXO sin permisos**: según PA-25, el rol NEXO no tiene semántica definida. Seedearlo sin permisos puede causar confusión.
  → **Mitigación**: se crea el rol con `is_active=true` pero sin registros en `RolPermiso`. Al resolver permisos, un NEXO tendrá lista vacía. Es un comportamiento correcto por ahora.

## Migration Plan

1. Leer `03_actores_y_roles.md` §3.3 y extraer la matriz completa como seed data
2. Crear modelos `Rol`, `Permiso`, `RolPermiso` sin `TenantScopedMixin`
3. Generar migración Alembic 003 con las tablas + seed data
4. Implementar en orden:
   - `repositories/rol_repository.py`, `repositories/permiso_repository.py`, `repositories/rol_permiso_repository.py`
   - `services/permiso_service.py`: `resolve_effective_permissions()`, `check_permission()`
   - `schemas/rbac.py`: Pydantic models para responses
   - `core/dependencies.py`: `require_permission` factory
   - `routers/roles.py`: endpoints de solo lectura del catálogo
   - Tests: seed data, permiso service, guard, endpoints
5. Actualizar CHANGES.md marcando C-04 como completado

**Rollback:** `alembic downgrade -1` elimina las tablas `rol`, `permiso`, `rol_permiso`. Los endpoints protegidos dejarían de funcionar (403 hasta que se implemente un fallback).

## Open Questions

- **Ninguna**. Las decisiones están cerradas por la KB (03_actores_y_roles.md, 08_arquitectura_propuesta.md). Las preguntas abiertas (PA-25 para NEXO, PA-01/PA-07 para estructura académica) no bloquean este change porque C-04 construye el catálogo y el guard, no la asignación contextual.
