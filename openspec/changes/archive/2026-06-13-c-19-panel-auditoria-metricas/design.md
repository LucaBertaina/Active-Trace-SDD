## Context

Este change agrega el **Panel de Interacciones del Sistema** (F9.1) y el **Log Completo de Auditoría** (F9.2) sobre la infraestructura de auditoría existente (C-05).

**Estado actual**:
- `AuditLog` model ya implementado con campos completos (fecha_hora, actor_id, impersonado_id, materia_id, accion, detalle, filas_afectadas, ip, user_agent).
- `AuditLogRepository` con métodos: `create()`, `get()`, `get_many()`, `count()`, y filtros por accion, actor_id, desde, hasta.
- Router `GET /api/v1/audit-log` con permiso `auditoria:consultar`, paginación, y scope de tenant.
- `Comunicacion` model con estados Pendiente → Enviando → Enviado/Error/Cancelado.
- `Asignacion` model que vincula usuarios con materias y roles.

**Restricciones**:
- El modelo `AuditLog` es append-only e inmutable — no se agregan campos nuevos.
- No se pueden modificar los métodos existentes del repository (retrocompatibilidad).
- El nuevo permiso `auditoria:ver` es distinto de `auditoria:consultar`.
- COORDINADOR con scope `(propio)` debe filtrar por sus materias asignadas.

## Goals / Non-Goals

**Goals:**
- Proveer 4 endpoints de consulta agregada bajo `/api/v1/auditoria/*`.
- Implementar scope `(propio)` para COORDINADOR vía `Asignacion` join.
- Agregar el permiso `auditoria:ver` al catálogo existente.
- Extender el endpoint `GET /api/v1/audit-log` con filtro opcional `estado_actividad`.
- Solo lectura — no se escribe sobre `AuditLog` ni `Comunicacion`.

**Non-Goals:**
- No se modifican los campos del modelo `AuditLog`.
- No se toca el router existente `audit_log.py` (salvo agregar filtro opcional).
- No se implementa UI frontend (esto pertenece a `C-24`).
- No se agregan métricas en tiempo real ni streaming — todo es consulta bajo demanda.

## Decisions

### D1 — Nuevo router `/auditoria` en lugar de extender el router `/audit-log` existente

**Decisión**: Crear `app/api/v1/routers/auditoria.py` con `prefix="/auditoria"`.

**Rationale**: El router existente expone consultas raw sobre `AuditLog`. Los nuevos endpoints son consultas agregadas (GROUP BY, conteos, distribuciones). Mezclar ambos en el mismo router mezclaría responsabilidades. Además, el permiso es diferente (`auditoria:ver` vs `auditoria:consultar`).

Alternativa considerada: Agregar los endpoints al router existente. Se descarta porque:
1. El permiso `auditoria:consultar` es para acceso granular a filas individuales.
2. El permiso `auditoria:ver` es para acceso a métricas agregadas/dashboard.
3. Son semánticas de consulta fundamentalmente distintas.

### D2 — Service layer separado `AuditoriaService`

**Decisión**: Crear `app/services/auditoria_service.py` con lógica de agregación y scope.

**Rationale**: Sigue Clean Architecture (Routers → Services → Repositories). Centraliza la lógica de scope `(propio)` y las transformaciones de datos agregados. El repository se mantiene enfocado en queries raw.

Flujo típico:
```
Router (auditoria.py)
  → Dependency: require_permission("auditoria:ver")
  → AuditoriaService(db, tenant_id, usuario_actual, es_admin)
    → AuditLogRepository.get_grouped_by_day(...)  [o nuevo método]
    → AuditLogRepository.get_count_by_action_grouped(...)
    → ComunicacionRepository.get_status_distribution(...)
```

### D3 — Scope `(propio)` implementado vía subquery de materias asignadas

**Decisión**: Para COORDINADOR (no ADMIN), se resuelven las `materia_id` asociadas al usuario vía `Asignacion` y se usan como filtro `IN (...)` en las queries.

**Rationale**: El scope `(propio)` no es un filtro por usuario (como en tareas), sino por materias supervisadas. Usar `Asignacion` es la fuente de verdad del dominio — ya modela qué materias supervisa cada usuario con qué rol.

Alternativa considerada: Filtro por `actor_id` (que el COORDINADOR solo vea acciones de usuarios que él supervisa). Se descarta porque F9.1 especifica "materias/docentes asignados" — la unidad de scope es la materia, no el actor. Un COORDINADOR debe ver la actividad de TODOS los actores dentro de sus materias, no solo la suya propia.

Implementación:
```python
class AuditoriaService:
    def __init__(self, db, tenant_id, usuario_id, roles_usuario):
        self.db = db
        self.tenant_id = tenant_id
        self.usuario_id = usuario_id
        self.es_admin = any(r.nombre == "ADMIN" for r in roles_usuario)
    
    async def _resolve_materias_scope(self) -> list[uuid.UUID] | None:
        """Returns None if ADMIN (no filter), or list of materia_ids for COORDINADOR."""
        if self.es_admin:
            return None  # No filter — all materias
        query = select(Asignacion.materia_id).where(
            Asignacion.tenant_id == self.tenant_id,
            Asignacion.usuario_id == self.usuario_id,
            Asignacion.materia_id.isnot(None),
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
```

### D4 — Nuevos métodos en `AuditLogRepository` para agregaciones

**Decisión**: Se agregan métodos específicos para cada agregación en el repository existente.

**Rationale**: El repository ya maneja queries sobre `AuditLog`. Añadir métodos de agregación mantiene la coherencia. No se modifica ningún método existente.

Métodos a agregar:
- `get_actions_per_day(tenant_id, materia_ids=None, desde=None, hasta=None, actor_id=None)` — `GROUP BY DATE(fecha_hora)` → lista de `(dia, total)`.
- `get_interactions_by_docente_materia(tenant_id, materia_ids=None, desde=None, hasta=None)` — `GROUP BY actor_id, materia_id, accion` → conteos.
- `get_recent_actions(tenant_id, materia_ids=None, desde=None, hasta=None, actor_id=None, limit=200)` — similar a `get_many()` pero sin offset, con limit default 200.

### D5 — `estado-comunicaciones` query sobre `ComunicacionRepository`

**Decisión**: El endpoint `GET /auditoria/estado-comunicaciones` consulta la tabla `comunicacion`, no `audit_log`, porque los estados de comunicación viven en `Comunicacion.estado`.

**Rationale**: Las comunicaciones tienen su propia tabla con su propio ciclo de estados. El log de auditoría solo registra que se ejecutó una acción de comunicación, pero no rastrea el estado actual de cada envío. La fuente de verdad para el estado actual es `Comunicacion`.

Se extiende `ComunicacionRepository` con:
- `get_status_distribution(tenant_id, materia_ids=None, desde=None, hasta=None, enviado_por=None)` — `GROUP BY estado, enviado_por, materia_id`.

### D6 — Filtros con subquery de scope

**Decisión**: Los filtros opcionales (materia, usuario, rango de fechas) se aplican SIEMPRE después del scope de tenant y del scope `(propio)`. No hay bypass posible.

**Rationale**: Seguridad por defecto. Un COORDINADOR no puede filtrar por una materia que no supervisa aunque la especifique explícitamente en la query — el scope base la excluiría.

### D7 — Catálogo de permisos

**Decisión**: Se agrega `auditoria:ver` al catálogo existente en la matriz rol-permiso.

**Rationale**: Es una capability nueva que necesita su propia guard. Los roles que obtienen este permiso: ADMIN (siempre), COORDINADOR (siempre), FINANZAS (opcional según configuración del tenant).

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|-----------|
| **Performance**: Agregaciones `GROUP BY` sobre `audit_log` sin índices compuestos pueden degradar para tenants con millones de registros. | Agregar índice compuesto `(tenant_id, fecha_hora, accion, actor_id, materia_id)` cubriendo las columnas de filtro más comunes. Monitorear `EXPLAIN ANALYZE` en staging. |
| **Scope complejo**: El scope `(propio)` requiere join contra `Asignacion`, que puede tener múltiples registros por usuario (varias materias, cohortes, vigencias). | La subquery scope filtra solo `materia_id` no nulas, sin considerar vigencia por ahora (el scope es sobre la asignación, no sobre el período auditado). Si se necesita filtrar por vigencia en el futuro, se agrega a la subquery. |
| **`estado-comunicaciones` depende del modelo `Comunicacion`**: Si ese modelo cambia en el futuro (C-12/C-13), el endpoint de auditoría podría romperse. | El método de repository en `ComunicacionRepository` es una query simple `GROUP BY`. Si el modelo cambia, solo se ajusta ese método — el servicio y el router no se tocan. |
| **ADMIN con scope total**: No debe poder ver datos de otros tenants. | El tenant_id SIEMPRE se resuelve del JWT y se aplica como primer filtro, antes que cualquier scope. El scope `(propio)` solo agrega un filtro adicional sobre materia, nunca quita el filtro de tenant. |

## Open Questions

1. **Vigencia de Asignacion para scope `(propio)`**: ¿Debemos filtrar solo asignaciones vigentes (fecha actual entre `desde` y `hasta`)? Por ahora se asume que sí, para evitar que un COORDINADOR vea materias de períodos anteriores. Confirmar durante code review.
