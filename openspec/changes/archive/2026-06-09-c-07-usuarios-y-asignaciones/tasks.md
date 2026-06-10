## 1. Modelos y Enums

- [x] 1.1 Agregar `EstadoUsuario` enum a `app/models/enums.py` (ACTIVO, INACTIVO)
- [x] 1.2 Extender modelo `User` en `app/models/user.py` con columnas PII: `dni`, `cuil`, `cbu`, `alias_cbu` (String(255) encryptados), `banco` (String(100)), `regional` (String(100), nullable), `legajo` (String(50), nullable), `legajo_profesional` (String(50), nullable), `facturador` (Boolean, default=False), `estado` (SAEnum EstadoUsuario, default=ACTIVO)
- [x] 1.3 Decidido: PII encrypt/decrypt se maneja en service layer (no en el modelo)
- [x] 1.4 Actualizar `app/models/__init__.py` para exportar `EstadoUsuario`
- [x] 1.5 Crear modelo `Asignacion` en `app/models/asignacion.py`
- [x] 1.6 Registrar `Asignacion` en `app/models/__init__.py`

## 2. Migración 005 Alembic

- [x] 2.1 Generar migración manual (autogenerate requiere DB activa; escrito a mano siguiendo patrón de 004)
- [x] 2.2 Revisar y ajustar migración: columnas PII nullable=True, `asignacion` con todas las FKs + ON DELETE RESTRICT
- [x] 2.3 **Ya cubierto por migración 003**: permisos `usuarios:gestionar` y `equipos:asignar` ya existen en seed de C-04
- [x] 2.4 **Ya cubierto por migración 003**: RolPermiso `usuarios:gestionar`→ADMIN y `equipos:asignar`→COORD/ADMIN ya existen

## 3. Schemas Pydantic

- [x] 3.1 Crear `app/schemas/usuarios.py` con UsuarioCreate, UsuarioUpdate, UsuarioResponse, UsuarioListResponse, UsuarioEstadoUpdate
- [x] 3.2 Agregar `estado` field a UsuarioResponse y `estado_vigencia` computed en AsignacionResponse
- [x] 3.3 Crear `app/schemas/asignacion.py` con AsignacionCreate, AsignacionUpdate, AsignacionResponse
- [x] 3.4 Agregar `AsignacionVigenciaFilter` schema
- [x] 3.5 Actualizar `CurrentUser` con campo `estado`

## 4. Repositories

- [x] 4.1 Extender `UserRepository` con `find_by_legajo()`, `get_many_with_filters()`, `update_pii()`
- [x] 4.2 Crear `AsignacionRepository` con `get_by_usuario()`, `get_active_by_usuario()`, `get_many_with_filters()`
- [x] 4.3 Registrar `AsignacionRepository` en `app/repositories/__init__.py`

## 5. Services

- [x] 5.1 Crear `UsuarioService` con `listar()`, `crear()` (encrypta PII), `obtener()` (descifra), `actualizar()` (re-encrypta), `desactivar()`
- [x] 5.2 Crear `AsignacionService` con CRUD + `_calcular_vigencia()` helper
- [x] 5.3 Actualizar `resolve_effective_permissions()` con parámetro `user_id` opcional (GAP-1)
- [x] 5.4 Agregar `DeprecationWarning` para path sin `user_id`

## 6. Cierre GAP-2: Alcance propio en require_permission

- [x] 6.1 Modificar `require_permission()` con `ownership_check` opcional
- [x] 6.2 En `_permiso_checker`, buscar alcance del permiso en RolPermiso matrix
- [x] 6.3 alcance='propio' + sin ownership_check → 403
- [x] 6.4 alcance='propio' + ownership_check → invocar, si False → 403
- [x] 6.5 Agregar `get_permiso_alcance()` en `RolPermisoRepository`

## 7. API Routers

- [x] 7.1 Crear `app/api/v1/routers/usuarios.py` con CRUD completo protegido por `usuarios:gestionar`
- [x] 7.2 Crear `app/api/v1/routers/asignaciones.py` con rutas anidadas y standalone, protegidas por `equipos:asignar`
- [x] 7.3 Registrar ambos routers en `__init__.py` y `main.py`

## 8. Tests

- [x] 8.1 Tests de modelos: test que `User` almacena PII cifrada y la descifra correctamente; test que `Asignacion` tiene FKs correctas y unique constraints
- [x] 8.2 Tests de repositorios: test CRUD `AsignacionRepository` con tenant scope; test filtros de vigencia en `get_active_by_usuario()`
- [x] 8.3 Tests de services: test `UsuarioService.crear()` encrypta PII; test `UsuarioService.obtener()` descifra para usuario autorizado; test `AsignacionService._calcular_vigencia()`
- [x] 8.4 Tests de GAP-1: test `resolve_effective_permissions()` con user_id retorna permisos de asignaciones vigentes; test que asignación vencida NO otorga permisos; test legacy mode con roles list sigue funcionando
- [x] 8.5 Tests de GAP-2: test `require_permission()` con alcance='propio' y ownership_check correcto permite acceso; test sin ownership_check deniega 403; test con alcance='general' bypassa ownership
- [x] 8.6 Tests de routers: test integración endpoints de usuarios y asignaciones con auth; test que usuario sin permiso recibe 403; test que PII se devuelve descifrada para ADMIN
- [x] 8.7 Test de migración 005: ejecutar upgrade + downgrade, verificar columnas y tabla existen
- [x] 8.8 Verificar cobertura ≥80% líneas, ≥90% reglas de negocio

## 9. Limpieza y Documentación

- [x] 9.1 Verificar que `User.roles` JSONB queda deprecated con comentario en el modelo y en `permiso_service.py`
- [x] 9.2 Verificar límite de 500 LOC en archivos modificados (User model, permiso_service, dependencies)
- [x] 9.3 Ejecutar suite completa de tests (313 tests pre-existentes + nuevos) y verificar que no hay regresiones
- [x] 9.4 Guardar en Engram la decisión de diseño (extender User, vigencia derivada, GAP-1/GAP-2 closure)
