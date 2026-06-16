## 1. Enums y Constantes

- [ ] 1.1 Agregar código `AUDIT_PERFIL_MODIFICAR = "PERFIL_MODIFICAR"` en `backend/app/services/audit_service.py`
- [ ] 1.2 Agregar código `AUDIT_MENSAJE_ENVIAR = "MENSAJE_ENVIAR"` en `backend/app/services/audit_service.py`
- [ ] 1.3 Agregar enums `EstadoHilo` (opcional, si se necesita estado del hilo — para MVP no es necesario, omitir)

## 2. Assets de Permisos (Base de Datos)

- [ ] 2.1 Agregar permiso `perfil:ver` (modulo=perfil, accion=ver) en `backend/seed_dev.py` ALL_PERMISOS
- [ ] 2.2 Agregar permiso `perfil:editar` (modulo=perfil, accion=editar) en `backend/seed_dev.py` ALL_PERMISOS
- [ ] 2.3 Agregar permiso `mensajeria:ver` (modulo=mensajeria, accion=ver) en `backend/seed_dev.py` ALL_PERMISOS
- [ ] 2.4 Agregar permiso `mensajeria:enviar` (modulo=mensajeria, accion=enviar) en `backend/seed_dev.py` ALL_PERMISOS

## 3. Modelos ORM

- [ ] 3.1 Crear `backend/app/models/hilo_mensaje.py` con modelo `HiloMensaje` (TimeStampedMixin, TenantScopedMixin): asunto (String 200), participantes (JSONB de UUIDs)
- [ ] 3.2 Crear `backend/app/models/mensaje.py` con modelo `Mensaje` (TimeStampedMixin, TenantScopedMixin): hilo_id (FK→HiloMensaje), remitente_id (FK→user), contenido (Text), leido_at (DateTime nullable)
- [ ] 3.3 Agregar índice GIN sobre `HiloMensaje.participantes` para búsqueda eficiente por participante
- [ ] 3.4 Exportar ambos modelos en `backend/app/models/__init__.py`

## 4. Migración Alembic

- [ ] 4.1 Generar migración Alembic: `alembic revision --autogenerate -m "c20_add_hilo_mensaje_and_mensaje"`
- [ ] 4.2 Revisar y corregir la migración autogenerada si es necesario (agregar índice GIN manualmente)

## 5. Schemas Pydantic

- [ ] 5.1 Crear `backend/app/schemas/perfil.py` con schemas: `PerfilResponseSchema` (todos los campos de User + PII descifrada, con `from_attributes=True` y `extra='forbid'`), `PerfilUpdateSchema` (campos editables, todos opcionales, sin cuil, con `extra='forbid'`)
- [ ] 5.2 Crear `backend/app/schemas/inbox.py` con schemas: `HiloCreateSchema` (asunto, participantes list[uuid.UUID], contenido), `MensajeCreateSchema` (contenido), `HiloResponseSchema` (id, asunto, participantes, created_at, ultimo_mensaje), `HiloDetalleSchema` (id, asunto, participantes, lista de mensajes), `MensajeResponseSchema` (id, hilo_id, remitente_id, contenido, leido_at, created_at), `HiloListSchema` (id, asunto, cantidad de mensajes, ultimo_mensaje_fecha, ultimo_mensaje_remitente)

## 6. Repositorios

- [ ] 6.1 Crear `backend/app/repositories/hilo_mensaje_repository.py` con `HiloMensajeRepository` (listar_por_participante que filtra por JSONB @> [user_id], obtener_con_mensajes que carga el hilo con mensajes, crear)
- [ ] 6.2 Crear `backend/app/repositories/mensaje_repository.py` con `MensajeRepository` (crear, listar_por_hilo, marcar_leidos que actualiza leido_at para mensajes de otros remitentes)

## 7. Servicios

- [ ] 7.1 Crear `backend/app/services/perfil_service.py` con `PerfilService`: método `obtener_perfil(user_id)` que busca el User, descifra PII y devuelve datos; método `actualizar_perfil(user_id, data)` que actualiza campos editables (excluye cuil), cifra PII antes de persistir, y registra audit log
- [ ] 7.2 Crear `backend/app/services/inbox_service.py` con `InboxService`: método `listar_hilos(usuario_id)` que retorna hilos del usuario con metadatos; método `obtener_hilo(hilo_id, usuario_id)` con validación de pertenencia y marcado de leídos; método `crear_hilo(usuario_id, data)` que crea HiloMensaje + Mensaje y registra audit; método `responder_hilo(hilo_id, usuario_id, contenido)` con validación de pertenencia y audit

## 8. Routers / API

- [ ] 8.1 Crear `backend/app/api/v1/routers/perfil.py`:
  - `GET /api/v1/perfil` con `require_permission("perfil:ver")` → retorna perfil del usuario autenticado
  - `PUT /api/v1/perfil` con `require_permission("perfil:editar")` → actualiza perfil, ignora cuil
- [ ] 8.2 Crear `backend/app/api/v1/routers/inbox.py`:
  - `GET /api/v1/inbox` con `require_permission("mensajeria:ver")` → lista hilos del usuario
  - `GET /api/v1/inbox/{id}` con `require_permission("mensajeria:ver")` → detalle del hilo + marca leídos
  - `POST /api/v1/inbox` con `require_permission("mensajeria:enviar")` → crear hilo con mensaje
  - `POST /api/v1/inbox/{id}/responder` con `require_permission("mensajeria:enviar")` → responder hilo
- [ ] 8.3 Registrar ambos routers en `backend/app/api/v1/router.py` o el centralizador de routers que use el proyecto

## 9. Tests

- [ ] 9.1 Tests de modelo: test_hilo_mensaje_model.py, test_mensaje_model.py (creación, campos, relaciones)
- [ ] 9.2 Tests de repositorio: test_hilo_mensaje_repository.py, test_mensaje_repository.py (CRUD, filtros, listar por participante)
- [ ] 9.3 Tests de servicio perfil (test_perfil_service.py): obtener perfil descifra PII, actualizar excluye cuil, actualizar cifra PII, audit log
- [ ] 9.4 Tests de servicio inbox (test_inbox_service.py): listar hilos, crear hilo con mensaje, responder, validación de pertenencia, audit log
- [ ] 9.5 Tests de API perfil (test_perfil_api.py): GET y PUT con autenticación, 401 sin auth, 403 sin permiso, 422 con campos extra
- [ ] 9.6 Tests de API inbox (test_inbox_api.py): listar, leer, crear, responder, 401/403/422

## 10. Seed y verificación final

- [ ] 10.1 Ejecutar `python seed_dev.py` para poblar los nuevos permisos
- [ ] 10.2 Ejecutar migración: `alembic upgrade head`
- [ ] 10.3 Ejecutar toda la suite de tests para verificar que no hay regresiones: `pytest -x --cov=app`
- [ ] 10.4 Verificar cobertura ≥80% líneas, ≥90% reglas de negocio
