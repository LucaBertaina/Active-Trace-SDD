## 1. Repository — new aggregation methods in AuditLogRepository

- [x] 1.1 Add `get_actions_per_day(tenant_id, materia_ids, desde, hasta, actor_id)` — `GROUP BY DATE(fecha_hora)` returning `list[dict]` with `fecha` and `total`
- [x] 1.2 Add `get_interactions_by_docente_materia(tenant_id, materia_ids, desde, hasta, actor_id)` — `GROUP BY actor_id, materia_id, accion` with counts
- [x] 1.3 Add `get_recent_actions(tenant_id, materia_ids, desde, hasta, actor_id, limit)` — reuses `_build_list_query` but supports optional materia_ids list filter in IN clause
- [x] 1.4 Extend `_build_list_query` to accept optional `materia_ids: list[uuid.UUID] | None` parameter and add `WHERE materia_id IN :materia_ids` when provided

## 2. Repository — new methods in ComunicacionRepository

- [x] 2.1 Add `get_status_distribution(tenant_id, materia_ids, desde, hasta, enviado_por)` — `GROUP BY estado, enviado_por, materia_id` returning distribution counts

## 3. Schemas — Pydantic DTOs for auditoria endpoints

- [x] 3.1 Create `app/schemas/auditoria.py` with schemas:
  - `AccionesPorDiaItem(fecha: date, total: int)`
  - `EstadoComunicacionItem(enviado_por: UUID, materia_id: UUID | None, estado: str, total: int)`
  - `InteraccionItem(actor_id: UUID, materia_id: UUID | None, accion: str, total: int)`
  - `UltimasAccionesResponse(items: list[AuditLogResponse], total: int, limit: int)` — reuses `AuditLogResponse` from `schemas/audit_log.py` or equivalent
- [x] 3.2 All schemas use `ConfigDict(extra='forbid')`

## 4. Service — AuditoriaService

- [x] 4.1 Create `app/services/auditoria_service.py` with `AuditoriaService(db, tenant_id, usuario_actual, roles_usuario)`
- [x] 4.2 Implement `_resolve_scope_materias()` — returns `None` for ADMIN, list of materia_ids via Asignacion for non-ADMIN
- [x] 4.3 Implement `get_acciones_por_dia(desde, hasta, materia_id, actor_id)` — delegates to repo with scope filter
- [x] 4.4 Implement `get_estado_comunicaciones(desde, hasta, materia_id, enviado_por)` — delegates to ComunicacionRepository with scope filter
- [x] 4.5 Implement `get_interacciones(desde, hasta, materia_id, actor_id)` — delegates to AuditLogRepository with scope filter
- [x] 4.6 Implement `get_ultimas_acciones(limit, desde, hasta, materia_id, actor_id)` — delegates to AuditLogRepository with scope filter

## 5. Router — auditoria.py

- [x] 5.1 Create `app/api/v1/routers/auditoria.py` with `APIRouter(prefix="/auditoria", tags=["auditoria"])`
- [x] 5.2 Add dependency `_get_service` factory creating `AuditoriaService` with current user context
- [x] 5.3 Implement `GET /auditoria/acciones-por-dia` — requires `auditoria:ver`, returns `list[AccionesPorDiaItem]`
- [x] 5.4 Implement `GET /auditoria/estado-comunicaciones` — requires `auditoria:ver`, returns `list[EstadoComunicacionItem]`
- [x] 5.5 Implement `GET /auditoria/interacciones` — requires `auditoria:ver`, returns `list[InteraccionItem]`
- [x] 5.6 Implement `GET /auditoria/ultimas-acciones` — requires `auditoria:ver`, returns `UltimasAccionesResponse`
- [x] 5.7 Register the new router in `app/api/v1/__init__.py` or equivalent

## 6. Permissions — add auditoria:ver to catalog

- [x] 6.1 Add `auditoria:ver` to the permission catalog/migration so it's available for role assignment
- [x] 6.2 Ensure ADMIN and COORDINADOR roles get `auditoria:ver` by default in the matriz rol-permiso (C-04)

## 7. Migration — performance indexes

- [x] 7.1 Create Alembic migration adding composite index `(tenant_id, fecha_hora, accion, actor_id, materia_id)` on `audit_log` for aggregation queries
- [x] 7.2 Create Alembic migration adding composite index `(tenant_id, estado, enviado_por, materia_id)` on `comunicacion` if not already present

## 8. Tests — panel-acciones-por-dia

- [x] 8.1 Test: return actions per day without filters
- [x] 8.2 Test: filter by date range (repo-level)
- [x] 8.3 Test: filter by materia
- [x] 8.4 Test: filter by actor (repo-level)
- [ ] 8.5 Test: COORDINADOR scope propio filters by assigned materias
- [x] 8.6 Test: requires auditoria:ver permission (403)
- [x] 8.7 Test: multi-tenant isolation

## 9. Tests — panel-estado-comunicaciones

- [x] 9.1 Test: return status distribution without filters
- [ ] 9.2 Test: filter by date range
- [x] 9.3 Test: filter by materia
- [x] 9.4 Test: filter by sender
- [ ] 9.5 Test: COORDINADOR scope propio
- [x] 9.6 Test: requires auditoria:ver permission
- [x] 9.7 Test: multi-tenant isolation

## 10. Tests — panel-interacciones

- [x] 10.1 Test: return interactions without filters
- [x] 10.2 Test: filter by date range (repo-level)
- [ ] 10.3 Test: filter by materia
- [ ] 10.4 Test: filter by actor
- [ ] 10.5 Test: COORDINADOR scope propio
- [x] 10.6 Test: requires auditoria:ver permission
- [x] 10.7 Test: multi-tenant isolation

## 11. Tests — panel-ultimas-acciones

- [x] 11.1 Test: return last 200 entries by default
- [x] 11.2 Test: configurable limit
- [ ] 11.3 Test: limit cap at 1000
- [ ] 11.4 Test: filter by date range
- [x] 11.5 Test: filter by materia (repo-level)
- [x] 11.6 Test: filter by actor (repo-level)
- [ ] 11.7 Test: COORDINADOR scope propio
- [x] 11.8 Test: requires auditoria:ver permission
- [x] 11.9 Test: multi-tenant isolation

## 12. Tests — audit-log-consulta estado_actividad filter

- [x] 12.1 Test: filter by active users (estado_actividad=activo)
- [x] 12.2 Test: filter by inactive users (estado_actividad=inactivo)
- [x] 12.3 Test: combined with other filters
