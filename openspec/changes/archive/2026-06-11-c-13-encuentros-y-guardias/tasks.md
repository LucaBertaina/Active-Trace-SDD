## 1. Enums y Modelos

- [x] 1.1 Agregar enums `DiaSemana` (Lunes–Domingo), `EstadoEncuentro` (Programado, Realizado, Cancelado), `EstadoGuardia` (Pendiente, Realizada, Cancelada) a `app/models/enums.py`
- [x] 1.2 Crear modelo `SlotEncuentro` en `app/models/slot_encuentro.py` con todos los atributos del diseño (tenant_id, asignacion_id, materia_id, titulo, hora, dia_semana, fecha_inicio, cant_semanas, fecha_unica, meet_url, vig_desde, vig_hasta) + mixins
- [x] 1.3 Crear modelo `InstanciaEncuentro` en `app/models/instancia_encuentro.py` con atributos (tenant_id, slot_id nullable, materia_id, fecha, hora, titulo, estado, meet_url, video_url, comentario) + mixins
- [x] 1.4 Crear modelo `Guardia` en `app/models/guardia.py` con atributos (tenant_id, asignacion_id, materia_id, carrera_id, cohorte_id, dia, horario, estado, comentarios, creada_at) + mixins
- [x] 1.5 Actualizar `app/models/__init__.py` para exportar los nuevos modelos y enums
- [x] 1.6 Generar migración Alembic con `alembic revision --autogenerate -m "add slot_encuentro, instancia_encuentro, guardia"` y verificar el SQL generado

## 2. Repositorios

- [x] 2.1 Crear `SlotEncuentroRepository` en `app/repositories/slot_encuentro_repository.py` con métodos: create, get, get_by_materia, soft_delete
- [x] 2.2 Crear `InstanciaEncuentroRepository` en `app/repositories/instancia_encuentro_repository.py` con métodos: create, get, get_by_materia, get_by_slot, update (estado, meet_url, video_url, comentario)
- [x] 2.3 Crear `GuardiaRepository` en `app/repositories/guardia_repository.py` con métodos: create, get, get_many (con filtros por materia, asignacion_id, carrera, cohorte, dia, estado, rango fechas), update (estado)
- [x] 2.4 Actualizar `app/repositories/__init__.py`

## 3. Schemas Pydantic

- [x] 3.1 Crear `app/schemas/encuentro.py` con schemas: `SlotEncuentroCreate`, `SlotEncuentroUpdate`, `SlotEncuentroResponse`, `InstanciaEncuentroCreate`, `InstanciaEncuentroUpdate`, `InstanciaEncuentroResponse`, `SlotConInstanciasResponse` — todos con `extra='forbid'`
- [x] 3.2 Crear `app/schemas/guardia.py` con schemas: `GuardiaCreate`, `GuardiaUpdate`, `GuardiaResponse`, `GuardiaListFilters` — todos con `extra='forbid'`
- [x] 3.3 Actualizar `app/schemas/__init__.py`

## 4. Servicios

- [x] 4.1 Crear `EncuentroService` en `app/services/encuentro_service.py` con métodos:
  - `crear_slot_recurrente()`: crea slot + genera N instancias en una transacción, valida fecha_inicio y cant_semanas
  - `crear_slot_unico()`: crea slot con fecha_unica + genera 1 instancia
  - `obtener_slot_con_instancias()`: slot + sus instancias
  - `listar_slots_por_materia()`
  - `actualizar_instancia()`: cambia estado, meet_url, video_url, comentario
  - `generar_bloque_html()`: genera HTML con calendario de encuentros
  - `eliminar_slot()`: soft-delete
- [x] 4.2 Crear `GuardiaService` en `app/services/guardia_service.py` con métodos:
  - `registrar_guardia()`: crea guardia con estado Pendiente
  - `actualizar_estado_guardia()`: cambia estado (Pendiente → Realizada | Cancelada)
  - `listar_guardias_propias()`: filtradas por usuario autenticado
  - `listar_guardias_global()`: todas las del tenant con filtros
  - `obtener_guardia()`
- [x] 4.3 Implementar auditoría en ambos servicios: registrar acciones en AuditLog vía `AuditService` (o repositorio directo)
- [x] 4.4 Actualizar `app/services/__init__.py`

## 5. Routers

- [x] 5.1 Crear router `encuentros.py` en `app/api/v1/routers/` con endpoints:
  - `POST /api/v1/encuentros/slots` — crear slot recurrente o único
  - `GET /api/v1/encuentros/slots` — listar slots por materia
  - `GET /api/v1/encuentros/slots/{slot_id}` — slot con instancias
  - `DELETE /api/v1/encuentros/slots/{slot_id}` — soft-delete slot
  - `GET /api/v1/encuentros/instancias` — listar instancias por materia o slot
  - `GET /api/v1/encuentros/instancias/{instancia_id}` — obtener instancia
  - `PATCH /api/v1/encuentros/instancias/{instancia_id}` — actualizar estado/metadatos
  - `GET /api/v1/encuentros/exportar-html` — generar bloque HTML (query param: materia_id)
- [x] 5.2 Crear router `guardias.py` en `app/api/v1/routers/` con endpoints:
  - `POST /api/v1/guardias` — registrar guardia
  - `GET /api/v1/guardias` — listar guardias (propias o global según rol)
  - `GET /api/v1/guardias/{guardia_id}` — obtener guardia
  - `PATCH /api/v1/guardias/{guardia_id}` — cambiar estado
- [x] 5.3 Aplicar guards de permisos: `require_permission("encuentros:gestionar")` en routers de encuentros, `require_permission("guardias:registrar")` en guardias
- [x] 5.4 Agregar routers al `app/api/v1/__init__.py` o `main.py`

## 6. Permisos

- [x] 6.1 Agregar permiso `encuentros:gestionar` al catálogo de permisos
- [x] 6.2 Agregar permiso `guardias:registrar` al catálogo de permisos
- [x] 6.3 Asignar `encuentros:gestionar` a roles TUTOR, PROFESOR, COORDINADOR, ADMIN en la matriz rol-permiso
- [x] 6.4 Asignar `guardias:registrar` a roles TUTOR, PROFESOR, COORDINADOR, ADMIN en la matriz rol-permiso

## 7. Export HTML

- [x] 7.1 Implementar template HTML (Jinja2 o f-string) para el bloque de encuentros con tabla responsive
- [x] 7.2 Implementar lógica en `EncuentroService.generar_bloque_html()` que consulta instancias de una materia y renderiza el template
- [x] 7.3 Agregar endpoint GET con `Content-Type: text/html`

## 8. Tests

- [x] 8.1 Tests de `SlotEncuentroRepository`: CRUD, tenant scope, soft-delete
- [x] 8.2 Tests de `InstanciaEncuentroRepository`: CRUD, get_by_materia, get_by_slot, update de estado/campos
- [x] 8.3 Tests de `GuardiaRepository`: CRUD, filtros (materia, estado, rango fechas), tenant scope
- [x] 8.4 Tests de `EncuentroService`:
  - Creación de slot recurrente genera N instancias con fechas correctas
  - Rechazo de cant_semanas > 52
  - Rechazo de fecha_inicio en pasado
  - Creación de slot único genera 1 instancia
  - Cambio de estado de instancia no afecta slot ni otras instancias
  - Soft-delete de slot preserva instancias
  - Generación de HTML con y sin encuentros
  - Auditoría registrada en cada acción
- [x] 8.5 Tests de `GuardiaService`:
  - Registro exitoso de guardia
  - Cambio de estado por creador y por COORDINADOR
  - Rechazo de modificación por otro tutor
  - Filtros de listado (propio vs global)
  - Auditoría registrada
- [x] 8.6 Tests de integración de endpoints (HTTPX): permisos, validaciones, flujos felices, 403, 404, 422
