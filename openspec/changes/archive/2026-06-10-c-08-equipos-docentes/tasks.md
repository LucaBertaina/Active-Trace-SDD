## 1. Extender repositorio (AsignacionRepository)

- [x] 1.1 Agregar filtro `cohorte_id` en `get_many_with_filters()` — añadir parámetro y cláusula WHERE condicional
- [x] 1.2 Implementar `get_equipo(materia_id, carrera_id, cohorte_id)` — query por tupla de equipo dentro del tenant, excluyendo soft-deleted
- [x] 1.3 Implementar `batch_create(asignaciones: list[Asignacion])` — bulk insert con `session.add_all()` y `session.flush()` para obtener IDs, transaccional
- [x] 1.4 Implementar `update_vigencia_equipo(materia_id, carrera_id, cohorte_id, desde, hasta)` — update masivo con `update()` de SQLAlchemy, solo campos no-None
- [x] 1.5 Implementar `validate_usuarios_en_tenant(usuario_ids: list[UUID])` — query `SELECT id FROM user WHERE id IN (...) AND tenant_id = ?` para validación pre-batch
- [x] 1.6 Implementar `count_equipo(materia_id, carrera_id, cohorte_id)` — contar asignaciones de un equipo (para validación pre-clonación)

## 2. Schemas Pydantic (equipo.py)

- [x] 2.1 Crear `EquipoCreate` para request de asignación masiva — `usuario_ids: list[UUID]` + `rol_id`, `materia_id`, `carrera_id`, `cohorte_id`, `comisiones`, `responsable_id`, `desde`, `hasta`
- [x] 2.2 Crear `EquipoClonarRequest` — `origen_materia_id`, `origen_carrera_id`, `origen_cohorte_id`, `destino_materia_id`, `destino_carrera_id`, `destino_cohorte_id`, `nuevo_desde`, `nuevo_hasta`
- [x] 2.3 Crear `EquipoVigenciaUpdate` — `desde: date | None`, `hasta: date | None` con validador `desde <= hasta`
- [x] 2.4 Crear `EquipoResponse` — lista de asignaciones con datos de usuario (nombre) para exportación, o reutilizar `AsignacionResponse` + nombre de usuario enriquecido
- [x] 2.5 Crear `EquipoExportResponse` — schema dummy para documentación (el response real es un archivo binario)

## 3. Service de Equipo (EquipoService)

- [x] 3.1 Implementar `mis_equipos(usuario_id, *, vigente, materia_id, carrera_id, cohorte_id, rol_id)` — delega a `AsignacionRepository.get_many_with_filters()` con usuario_id y filtros opcionales
- [x] 3.2 Implementar `obtener_equipo(materia_id, carrera_id, cohorte_id)` — delega a `repo.get_equipo()`
- [x] 3.3 Implementar `asignacion_masiva(usuario_ids, rol_id, materia_id, carrera_id, cohorte_id, comisiones, responsable_id, desde, hasta)` — valida usuarios → construye objetos → llama `repo.batch_create()` → registra audit
- [x] 3.4 Implementar `clonar_equipo(origen, destino, nuevo_desde, nuevo_hasta)` — valida origen tenga vigentes → valida destino vacío → obtiene vigentes → mapea a nuevas entidades → batch_create → registra audit
- [x] 3.5 Implementar `actualizar_vigencia_equipo(materia_id, carrera_id, cohorte_id, desde, hasta)` — delega a `repo.update_vigencia_equipo()` → registra audit
- [x] 3.6 Implementar `exportar_equipo(materia_id, carrera_id, cohorte_id)` — obtiene equipo con datos de usuario → genera .xlsx con openpyxl → retorna bytes

## 4. Exportación .xlsx

- [x] 4.1 Crear helper `_generar_xlsx_equipo(asignaciones, materia, carrera, cohorte)` que construye workbook openpyxl con formato profesional (encabezados bold, columnas: Docente | Rol | Materia | Carrera | Cohorte | Comisiones | Desde | Hasta | Estado)
- [x] 4.2 Integrar helper en `EquipoService.exportar_equipo()` — crear workbook en memoria (`BytesIO`) y retornar contenido binario

## 5. Router de Equipos

- [x] 5.1 Crear `app/api/v1/routers/equipos.py` con `APIRouter(prefix="/equipos", tags=["equipos"])`
- [x] 5.2 Implementar dependency `_get_equipo_service()` que instancia `EquipoService`
- [x] 5.3 Implementar `GET /equipos/mis-equipos` con filtros (vigente, materia_id, carrera_id, cohorte_id, rol_id), protegido con `require_permission("equipos:ver")`
- [x] 5.4 Implementar `GET /equipos/{materia_id}/{carrera_id}/{cohorte_id}` para consulta de equipo completo, protegido con `require_permission("equipos:ver")`
- [x] 5.5 Implementar `POST /equipos/asignacion-masiva` con schema `EquipoCreate`, protegido con `require_permission("equipos:asignar")`
- [x] 5.6 Implementar `POST /equipos/clonar` con schema `EquipoClonarRequest`, protegido con `require_permission("equipos:asignar")`
- [x] 5.7 Implementar `PATCH /equipos/{materia_id}/{carrera_id}/{cohorte_id}/vigencia` con schema `EquipoVigenciaUpdate`, protegido con `require_permission("equipos:asignar")`
- [x] 5.8 Implementar `GET /equipos/{materia_id}/{carrera_id}/{cohorte_id}/exportar` que devuelve `StreamingResponse` con .xlsx, protegido con `require_permission("equipos:ver")`

## 6. Registrar rutas y permisos

- [x] 6.1 Agregar `equipos_router` en `app/api/v1/routers/__init__.py` — importar y agregar a `__all__`
- [x] 6.2 Agregar permiso `equipos:ver` en la matriz RBAC (`core/permissions.py`) — asignar a PROFESOR, TUTOR, NEXO, COORDINADOR, ADMIN

## 7. Tests

- [x] 7.1 Escribir tests para `AsignacionRepository.get_equipo()` — fixture con 3 asignaciones en un equipo, verificar retorno correcto
- [x] 7.2 Escribir tests para `AsignacionRepository.batch_create()` — crear 3 asignaciones, verificar persistencia y rollback en error
- [x] 7.3 Escribir tests para `AsignacionRepository.update_vigencia_equipo()` — modificar vigencia y verificar cambio en DB
- [x] 7.4 Escribir tests para `EquipoService.mis_equipos()` — mock repositorio, verificar filtros
- [x] 7.5 Escribir tests para `EquipoService.asignacion_masiva()` — caso exitoso, caso usuario inexistente
- [x] 7.6 Escribir tests para `EquipoService.clonar_equipo()` — clonación exitosa, origen sin vigentes, destino ocupado
- [x] 7.7 Escribir tests para `EquipoService.actualizar_vigencia_equipo()` — modificación exitosa, desde > hasta
- [x] 7.8 Escribir tests para endpoint `GET /equipos/mis-equipos` — autenticado, filtros, 403 sin permiso
- [x] 7.9 Escribir tests para endpoint `POST /equipos/asignacion-masiva` — 201, 422, 403
- [x] 7.10 Escribir tests para endpoint `POST /equipos/clonar` — 201, 409, 422, 403
- [x] 7.11 Escribir tests para endpoint `PATCH /equipos/{...}/vigencia` — 200, 422, 403
- [x] 7.12 Escribir tests para endpoint `GET /equipos/{...}/exportar` — 200 con .xlsx válido, 403

## 8. Auditoría

- [x] 8.1 Integrar logging de auditoría con código `ASIGNACION_MODIFICAR` en todas las operaciones de escritura del `EquipoService` (asignación masiva, clonar, vigencia)
