## 1. Modelo AuditLog + Repositorio (TDD)

- [x] 1.1 **RED**: Escribir test de modelo `test_audit_log_model_fields` — verifica columnas, herencia (NO `TimeStampedMixin`, NO `deleted_at`), FK a tenant, actor, impersonado
- [x] 1.2 **GREEN**: Implementar `AuditLog` model en `app/models/audit_log.py` (sin `TimeStampedMixin`, sin `TenantScopedMixin`, con `tenant_id` como FK directa, sin `deleted_at`)
- [x] 1.3 **RED**: Escribir test de repositorio `test_audit_log_repository_create` — crear registro, verificar persistencia
- [x] 1.4 **RED**: Escribir test `test_audit_log_repository_no_update` — verificar que `update()` no existe en el repositorio
- [x] 1.5 **RED**: Escribir test `test_audit_log_repository_no_delete` — verificar que `soft_delete()` no existe y `session.execute(delete(...))` falla (requiere trigger DB)
- [x] 1.6 **GREEN**: Implementar `AuditLogRepository` en `app/repositories/audit_log_repository.py` (solo `create`, `get`, `get_many` — sin `update`, sin `soft_delete`. No hereda de `BaseRepository`)
- [x] 1.7 **TRIANGULATE**: Test de `get_many` con filtros + paginación + `(tenant_id, fecha_hora DESC)` ordering
- [x] 1.8 **REFACTOR**: Asegurar ≤500 LOC, imports limpios, tipos correctos
- [x] 1.9 Exportar `AuditLog` en `app/models/__init__.py` y `AuditLogRepository` en `app/repositories/__init__.py`

## 2. Migración 006: audit_log + seed permisos

- [x] 2.1 **RED**: Escribir test de migración `test_migration_006_creates_audit_log_table` — verificar existencia de tabla, columnas, tipos, FK, índices
- [x] 2.2 **RED**: Escribir test de migración `test_migration_006_seeds_impersonacion_permiso` — verificar que `impersonacion:usar` y `auditoria:consultar` existen en la tabla `permiso`
- [x] 2.3 **RED**: Escribir test de migración `test_migration_006_trigger_rejects_update_delete` — verificar que UPDATE/DELETE lanzan excepción PostgreSQL
- [x] 2.4 **GREEN**: Generar migración Alembic 006 (`audit_log` table, FK constraints, índices, trigger `audit_log_append_only`, seed permisos, seed RolPermiso)
- [x] 2.5 **TRIANGULATE**: Test de rollback de migración — `downgrade()` revierte correctamente

## 3. Audit Service + Helper (TDD)

- [x] 3.1 **RED**: Escribir test `test_audit_service_creates_entry` — llama `audit()` con parámetros mínimos, verifica registro en DB
- [x] 3.2 **RED**: Escribir test `test_audit_service_with_detalle` — detalle JSON se persiste correctamente
- [x] 3.3 **RED**: Escribir test `test_audit_service_with_impersonacion` — ambos IDs se persisten
- [x] 3.4 **RED**: Escribir test `test_audit_service_with_materia` — materia_id se persiste
- [x] 3.5 **RED**: Escribir test `test_audit_constants_have_correct_values` — verificar constantes de acción
- [x] 3.6 **GREEN**: Implementar `app/services/audit_service.py` con función `audit()` + constantes `AUDIT_*`
- [x] 3.7 **TRIANGULATE**: Test de `audit()` con parámetros por defecto (`ip="SYSTEM"`)
- [x] 3.8 Exportar en `app/services/__init__.py`

## 4. CurrentUser + Impersonación Context (TDD)

- [x] 4.1 **RED**: Escribir test `test_current_user_impersonado_id_field` — schema acepta `impersonado_id` opcional
- [x] 4.2 **RED**: Escribir test `test_impersonation_context_var` — `set_impersonated_user()` / `get_impersonated_user()` funcionan con contextvars
- [x] 4.3 **RED**: Escribir test `test_impersonation_cleared_between_requests` — context var no se fuga entre tests/requests
- [x] 4.4 **GREEN**: Implementar `_impersonated_user` contextvar en `app/core/impersonacion.py` con funciones `set_impersonated_user()`, `get_impersonated_user()`, `clear_impersonation()`
- [x] 4.5 **GREEN**: Extender `CurrentUser` en `app/schemas/auth.py` con campo `impersonado_id: uuid.UUID | None = None`
- [x] 4.6 **GREEN**: Actualizar `get_current_user` en `app/core/dependencies.py` para detectar impersonación activa y setear `impersonado_id`
- [x] 4.7 **TRIANGULATE**: Test de integración — request normal vs impersonado, verificar `CurrentUser.impersonado_id`

## 5. Router Impersonación (TDD)

- [x] 5.1 **RED**: Escribir test de router `test_impersonacion_iniciar_exitoso` — POST con permiso, usuario válido → 200 + audit entry
- [x] 5.2 **RED**: Escribir test `test_impersonacion_iniciar_sin_permiso` → 403
- [x] 5.3 **RED**: Escribir test `test_impersonacion_iniciar_usuario_inexistente` → 404
- [x] 5.4 **RED**: Escribir test `test_impersonacion_iniciar_usuario_inactivo` → 400
- [x] 5.5 **RED**: Escribir test `test_impersonacion_iniciar_auto_impersonacion` → 400
- [x] 5.6 **RED**: Escribir test `test_impersonacion_iniciar_cross_tenant` → 404
- [x] 5.7 **RED**: Escribir test `test_impersonacion_finalizar_exitoso` → 200 + audit entry + impersonación limpiada
- [x] 5.8 **RED**: Escribir test `test_impersonacion_finalizar_sin_sesion_activa` → 400
- [x] 5.9 **RED**: Escribir test `test_impersonacion_activo_con_sesion` / `test_impersonacion_activo_sin_sesion`
- [x] 5.10 **GREEN**: Implementar router `app/api/v1/routers/impersonacion.py` con endpoints `POST /iniciar`, `POST /finalizar`, `GET /activo`
- [x] 5.11 **TRIANGULATE**: Test E2E — iniciar → finalizar → verificar entries en audit log (cubierto en 5.1 + 5.7)
- [x] 5.12 Registrar router en `app/main.py`

## 6. Router Consulta Audit Log (TDD)

- [ ] 6.1 **RED**: Escribir test `test_audit_log_listar_sin_filtros` — GET /api/v1/audit-log → 200 + paginación + entries ordenados por fecha DESC
- [ ] 6.2 **RED**: Escribir test `test_audit_log_filtrar_por_accion` — query param `accion`
- [ ] 6.3 **RED**: Escribir test `test_audit_log_filtrar_por_fechas` — query params `desde`, `hasta`
- [ ] 6.4 **RED**: Escribir test `test_audit_log_filtrar_por_actor` — query param `actor_id`
- [ ] 6.5 **RED**: Escribir test `test_audit_log_sin_permiso` → 403
- [ ] 6.6 **RED**: Escribir test `test_audit_log_multi_tenant_aislamiento` — tenant A no ve datos de tenant B
- [ ] 6.7 **RED**: Escribir test `test_audit_log_paginacion_maximo` — limit > 1000 se capa a 1000
- [ ] 6.8 **GREEN**: Implementar router `app/api/v1/routers/audit_log.py` con endpoint `GET /` y lógica de filtros en `AuditLogRepository.get_many()`
- [ ] 6.9 **GREEN**: Implementar schemas Pydantic `AuditLogResponse`, `AuditLogListResponse` con `total`, `limit`, `offset`
- [ ] 6.10 Registrar router en `app/api/v1/router.py`

## 7. Integración y limpieza

- [ ] 7.1 Verificar que tests de migración truncan seed tables al final (patrón existente)
- [ ] 7.2 Verificar que `test_migrations.py` existente no contamina — agregar cleanup de audit_log si es necesario
- [ ] 7.3 Ejecutar suite completa de tests del proyecto: `pytest -x --tb=short`
- [ ] 7.4 Verificar cobertura: ≥80% líneas, ≥90% reglas de negocio en módulos nuevos
- [ ] 7.5 Marcar C-05 como completado en CHANGES.md
