## 1. Permisos y catálogo RBAC

- [ ] 1.1 Crear permiso `comunicacion:enviar` en seed de permisos del tenant
- [ ] 1.2 Crear permiso `comunicacion:aprobar` en seed de permisos del tenant
- [ ] 1.3 Asignar `comunicacion:enviar` a roles: PROFESOR (scope propio), COORDINADOR, ADMIN en el seed
- [ ] 1.4 Asignar `comunicacion:aprobar` a roles: COORDINADOR, ADMIN en el seed
- [ ] 1.5 Agregar constantes de auditoría: `AUDIT_COMUNICACION_ENVIAR`, `AUDIT_COMUNICACION_APROBAR`, `AUDIT_COMUNICACION_RECHAZAR` a `app/services/audit_service.py`

## 2. Modelo y migración

- [ ] 2.1 Crear enum `EstadoComunicacion` en `app/models/enums.py` (PENDIENTE, ENVIANDO, ENVIADO, ERROR, CANCELADO)
- [ ] 2.2 Crear modelo ORM `Comunicacion` en `app/models/comunicacion.py` con `TimeStampedMixin`, `TenantScopedMixin`, todos los campos (incluyendo `template_vars` JSONB nullable, `destinatario` String — cifrado a nivel aplicación)
- [ ] 2.3 Agregar columna `requiere_aprobacion_masiva` (Boolean, default false) al modelo `Tenant`
- [ ] 2.4 Exportar `Comunicacion` y `EstadoComunicacion` en `app/models/__init__.py`
- [ ] 2.5 Crear migración Alembic `00N`: tabla `comunicacion` + columna `requiere_aprobacion_masiva` en `tenant`
- [ ] 2.6 Implementar método `transicionar_estado(nuevo_estado)` en el modelo `Comunicacion` con validación de transiciones permitidas

## 3. Repositorio de comunicaciones

- [ ] 3.1 Crear `app/repositories/comunicacion_repository.py` con `ComunicacionRepository`
- [ ] 3.2 Método `create(comunicacion)` — crear un registro
- [ ] 3.3 Método `create_many(comunicaciones[])` — batch insert para enqueue masivo
- [ ] 3.4 Método `get_by_lote(lote_id, tenant_id)` — obtener todas las comunicaciones de un lote
- [ ] 3.5 Método `get_lotes_summary(tenant_id)` — agregados por lote (total, pendientes, enviados, errores, cancelados)
- [ ] 3.6 Método `get_pendientes_para_despachar(tenant_id, batch_size, requiere_aprobacion)` — query con `FOR UPDATE SKIP LOCKED` para worker
- [ ] 3.7 Método `get_stuck_enviando(timeout_minutes)` — detectar mensajes atorados en Enviando
- [ ] 3.8 Método `aprobar_lote(lote_id, aprobado_por)` — transicionar todos los Pendiente de un lote a Enviando
- [ ] 3.9 Método `rechazar_lote(lote_id)` — transicionar todos los Pendiente de un lote a Cancelado
- [ ] 3.10 Método `cancelar(id, tenant_id)` — cancelar un mensaje individual

## 4. Schemas Pydantic

- [ ] 4.1 Crear `app/schemas/comunicacion.py` con todos los schemas
- [ ] 4.2 `ComunicacionPreviewRequest` — `asunto_template`, `cuerpo_template`, `destinatarios[]` con `template_vars`
- [ ] 4.3 `ComunicacionPreviewResponse` — `previews[]` con `destinatario` (ofuscado), `asunto`, `cuerpo`
- [ ] 4.4 `ComunicacionEnviarRequest` — `materia_id`, `entrada_padron_ids[]`, `asunto_template`, `cuerpo_template`, `template_vars_defaults` opcional
- [ ] 4.5 `ComunicacionResponse` — `id`, `destinatario` (ofuscado), `asunto`, `estado`, `lote_id`, `enviado_at`, `error_msg`
- [ ] 4.6 `ComunicacionLoteResponse` — `lote_id`, `total`, `pendientes`, `enviados`, `errores`, `cancelados`
- [ ] 4.7 `ComunicacionPreviewDestinatario` — `entrada_padron_id`, `template_vars` opcional
- [ ] 4.8 Todos los schemas con `model_config = ConfigDict(extra='forbid', from_attributes=True)`

## 5. Service de comunicaciones

- [ ] 5.1 Crear `app/services/comunicacion_service.py` con `ComunicacionService`
- [ ] 5.2 Método `preview(asunto_template, cuerpo_template, destinatarios, materia_id)` — sustitución de variables, ofuscación de email
- [ ] 5.3 Helper `_resolver_template(texto, template_vars)` — reemplazo de `{{...}}` placeholders
- [ ] 5.4 Helper `_resolver_destinatarios(entrada_padron_ids, materia_id, template_vars_defaults, tenant_id)` — resuelve emails y vars desde EntradaPadron
- [ ] 5.5 Helper `_ofuscar_email(email)` — ofuscación parcial (ej: `l***@example.com`)
- [ ] 5.6 Método `enqueue(materia_id, entrada_padron_ids, asunto_template, cuerpo_template, template_vars_defaults, usuario, tenant_id)` — crear lote + registros Comunicacion con cifrado
- [ ] 5.7 Método `aprobar_lote(lote_id, aprobador_id, tenant_id)` — transicionar lote a Enviando + auditoría
- [ ] 5.8 Método `rechazar_lote(lote_id, aprobador_id, tenant_id)` — transicionar lote a Cancelado + auditoría
- [ ] 5.9 Método `cancelar(comunicacion_id, usuario_id, tenant_id)` — cancelar individual + auditoría
- [ ] 5.10 Método `listar_lotes(tenant_id)` — obtener resumen de lotes
- [ ] 5.11 Método `obtener_lote(lote_id, tenant_id)` — detalle de un lote

## 6. Worker de despacho

- [ ] 6.1 Crear `app/workers/comunicacion_dispatch.py`
- [ ] 6.2 Definir clase abstracta `EmailSender` con método `async send(destinatario, asunto, cuerpo) -> bool`
- [ ] 6.3 Implementar `MockEmailSender` — log + return True
- [ ] 6.4 Implementar `SmtpEmailSender` — conexión SMTP async con `aiosmtplib`
- [ ] 6.5 Implementar `_communication_dispatch_loop()` — polling loop principal
- [ ] 6.6 Implementar lógica de query: `SELECT ... FOR UPDATE SKIP LOCKED` filtrando Pendiente elegibles
- [ ] 6.7 Implementar decrypt de destinatario al momento del envío
- [ ] 6.8 Implementar manejo de stuck: marcar como Error mensajes en Enviando > timeout
- [ ] 6.9 Integrar dispatch loop en `workers/main.py` como tarea del TaskGroup

## 7. Router de comunicaciones

- [ ] 7.1 Crear `app/api/v1/routers/comunicaciones.py`
- [ ] 7.2 Endpoint `POST /api/v1/comunicaciones/preview` con guard `comunicacion:enviar`
- [ ] 7.3 Endpoint `POST /api/v1/comunicaciones/enviar` con guard `comunicacion:enviar` + verificación scope propio
- [ ] 7.4 Endpoint `PATCH /api/v1/comunicaciones/{id}/cancelar` con guard `comunicacion:enviar`
- [ ] 7.5 Endpoint `GET /api/v1/comunicaciones/lotes` con guard `comunicacion:enviar`
- [ ] 7.6 Endpoint `GET /api/v1/comunicaciones/lotes/{lote_id}` con guard `comunicacion:enviar`
- [ ] 7.7 Endpoint `PATCH /api/v1/comunicaciones/lotes/{lote_id}/aprobar` con guard `comunicacion:aprobar`
- [ ] 7.8 Endpoint `PATCH /api/v1/comunicaciones/lotes/{lote_id}/rechazar` con guard `comunicacion:aprobar`
- [ ] 7.9 Registrar el router en `app/main.py` + `app/api/v1/routers/__init__.py`
- [ ] 7.10 Auditoría en todos los endpoints que modifican estado

## 8. Tests

- [ ] 8.1 Tests de modelo (TDD): crear Comunicacion, validar estados, transiciones válidas e inválidas (6 tests)
- [ ] 8.2 Tests de cifrado (TDD): destinatario cifrado en DB, decrypt round-trip, ofuscación (3 tests)
- [ ] 8.3 Tests de preview (TDD): sustitución de variables, múltiples destinatarios, variables faltantes, ofuscación, 403 sin permiso (6 tests)
- [ ] 8.4 Tests de enqueue (TDD): creación de lote, resolución de emails, cifrado, batch size, audit event, scope propio (6 tests)
- [ ] 8.5 Tests de cancelación (TDD): cancelar Pendiente, 409 en terminal/Enviando, 404, audit (5 tests)
- [ ] 8.6 Tests de aprobación (TDD): aprobar/rechazar lote, idempotencia, 403 sin permiso, audit (6 tests)
- [ ] 8.7 Tests de worker (TDD): dispatch loop procesa Pendiente, FOR UPDATE SKIP LOCKED, skip si requiere aprobación, stuck timeout, error handling (6 tests)
- [ ] 8.8 Tests de permisos (TDD): 403 sin `comunicacion:enviar`, 403 sin `comunicacion:aprobar` (2 tests)
- [ ] 8.9 Tests de migración (TDD): aplicar y revertir migración, columnas correctas (2 tests)

## 9. Integración final

- [ ] 9.1 Verificar que todos los tests pasan (pytest)
- [ ] 9.2 Verificar cobertura ≥80% líneas, ≥90% reglas de negocio
- [ ] 9.3 Verificar que el router se registra correctamente en la app
- [ ] 9.4 Verificar que el worker arranca con el dispatch loop integrado
- [ ] 9.5 Verificar que los seeds de permisos incluyen `comunicacion:enviar` y `comunicacion:aprobar`
