## Context

El módulo de Encuentros y Guardias cubre la Épica 6 del producto (F6.1–F6.6). Los docentes necesitan planificar encuentros sincrónicos (clases virtuales), tanto recurrentes como únicos, y los tutores registrar las guardias de atención a alumnos. La coordinación requiere una vista transversal de toda la actividad.

Actualmente el proyecto tiene implementados:
- **C-06** (estructura académica): modelos `Materia`, `Carrera`, `Cohorte`.
- **C-07** (usuarios y asignaciones): modelos `Usuario`, `Asignacion`, repositorios, servicios y routers.
- **C-04** (RBAC): sistema de permisos finos con guards `require_permission`.
- **C-05** (audit-log): modelo `AuditLog` con registro de acciones.

Este change se apoya en esas bases: las FKs apuntan a Materia, Asignacion, Carrera, Cohorte; los endpoints usan guards de permisos; las acciones significativas se auditan.

## Goals / Non-Goals

**Goals:**
- Modelar `SlotEncuentro`, `InstanciaEncuentro` y `Guardia` con multi-tenancy row-level.
- Soportar dos modos de creación de slot: recurrente (genera N instancias vía `cant_semanas`) y único (fecha única, 1 instancia).
- Permitir edición individual de instancias (estado, meet_url, video_url, comentario) sin afectar al slot ni a otras instancias (RN-14).
- Proveer generación de bloque HTML con el calendario de encuentros para embeber en el LMS.
- Proveer registro de guardias por TUTOR/PROFESOR y consulta global + export por COORDINADOR/ADMIN.
- Asegurar que toda acción significativa quede registrada en AuditLog.
- Asegurar aislamiento multi-tenant: `tenant_id` en cada tabla y filtro por defecto en repositorios.

**Non-Goals:**
- Notificaciones automáticas a alumnos cuando se crea/modifica un encuentro (fuera de scope, pertenece a Épica 3).
- Integración directa con videoconferencia (solo se almacena la URL).
- Sincronización bidireccional con el LMS (el bloque HTML se genera para copia manual).
- Modificación masiva de instancias (solo edición individual).

## Decisions

### D1. Generación de instancias en el servicio, no en el modelo

**Decisión**: la lógica de generación de instancias recurrentes vive en `EncuentroService.crear_slot()`, no en el modelo ni en un worker asíncrono.

**Alternativa considerada**: worker async que genera instancias después de crear el slot.

**Por qué**: la generación es instantánea (N instancias, con N típicamente < 20) y no requiere procesamiento externo. Un worker agrega complejidad innecesaria. El servicio crea el slot, genera las N instancias en una transacción y devuelve el slot con sus instancias.

### D2. SlotEncuentro como entidad separada de InstanciaEncuentro

**Decisión**: dos tablas separadas con FK `slot_id → SlotEncuentro.id` (nullable para encuentros únicos).

**Alternativa considerada**: una sola tabla con un campo `recurrencia` JSONB y un flag `es_slot`.

**Por qué**: tener dos tablas permite que cada instancia tenga su propio estado independiente (RN-14), facilita las consultas (cada instancia es un registro plano) y el slot puede modificarse sin afectar instancias ya creadas. El modelo relacional es más limpio para este caso de uso.

### D3. Encuentro único como SlotEncuentro con fecha_unica + cant_semanas=0

**Decisión**: un encuentro único se modela como un `SlotEncuentro` con `fecha_unica` seteada, `cant_semanas=0` y `dia_semana` nullable. Se genera exactamente 1 instancia.

**Alternativa considerada**: crear directamente una `InstanciaEncuentro` sin slot asociado.

**Por qué**: mantener el slot como registro de "planeación" incluso para encuentros únicos permite tener trazabilidad de quién lo creó (FK a Asignacion) y unifica el flujo de creación. La instancia queda vinculada al slot aunque sea un único encuentro.

### D4. Guardia con datos desnormalizados de materia/carrera/cohorte

**Decisión**: `Guardia` incluye `materia_id`, `carrera_id` y `cohorte_id` como FKs directas, además de `asignacion_id`.

**Por qué**: aunque la carrera y cohorte son derivables de la asignación, tenerlas como FKs directas simplifica las consultas globales de coordinación (filtrar guardias por carrera/cohorte sin joins adicionales) y respeta el modelo de datos de la KB (E11). El costo de almacenamiento es marginal.

### D5. Export HTML como endpoint REST, no como worker

**Decisión**: la generación del bloque HTML es un endpoint GET síncrono que devuelve texto/html.

**Alternativa considerada**: worker que genera el HTML y lo almacena para descarga posterior.

**Por qué**: la generación es ligera (consulta encuentros de una materia + template Jinja2 o f-string). No hay proceso batch. El docente necesita el bloque inmediatamente para copiarlo al LMS.

### D6. Permisos: `encuentros:gestionar` y `guardias:registrar`

**Decisión**: se crean dos nuevos permisos en el catálogo. `encuentros:gestionar` cubre CRUD de slots, instancias y export. `guardias:registrar` cubre escritura de guardias. La lectura de guardias propias no requiere permiso adicional (el tutor ve las suyas). La lectura global requiere `guardias:registrar` también (coordinación).

**Mapeo a la matriz de capacidades**:
| Capacidad | Permiso | ALUMNO | TUTOR | PROFESOR | COORD | ADMIN |
|-----------|---------|--------|-------|----------|-------|-------|
| Gestionar encuentros | `encuentros:gestionar` | — | ✅ (todas) | ✅ (propias) | ✅ (todas) | ✅ (todas) |
| Registrar guardias | `guardias:registrar` | — | ✅ (propias) | ✅ (propias) | ✅ (todas) | ✅ (todas) |

### D7. AuditLog: códigos de acción específicos

Se registran en AuditLog las siguientes acciones:
- `ENCUENTRO_SLOT_CREAR` — creación de slot recurrente o único (incluye cantidad de instancias generadas en `detalle`).
- `ENCUENTRO_INSTANCIA_MODIFICAR` — cambio de estado o metadatos de una instancia.
- `ENCUENTRO_EXPORTAR_HTML` — generación de bloque HTML.
- `GUARDIA_CREAR` — registro de una guardia.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| [R1] Slots con muchas semanas (ej. 30+) generan muchas instancias en una transacción | El límite práctico es pequeño (típicamente 15-20 semanas por cuatrimestre). Si se necesita, se puede agregar validación de `cant_semanas <= 52`. |
| [R2] Un slot recurrente con fecha_inicio en el pasado podría generar instancias vencidas al crearse | El servicio debe validar que `fecha_inicio` no sea anterior a hoy, o en todo caso generar solo instancias futuras. |
| [R3] Duplicación de datos entre SlotEncuentro e InstanciaEncuentro para encuentros únicos | Aceptado por diseño (D3). El slot único ocupa una fila adicional pero simplifica la trazabilidad. |
| [R4] La exportación HTML podría incluir URLs sensibles (meet_url) | El endpoint requiere autenticación y permiso. El HTML generado se entrega al docente autenticado. El riesgo es inherente al caso de uso (el docente pega el HTML en el LMS). |

## Migration Plan

1. Agregar enums `DiaSemana`, `EstadoEncuentro`, `EstadoGuardia` a `app/models/enums.py`.
2. Crear modelos `SlotEncuentro`, `InstanciaEncuentro`, `Guardia` con sus mixins.
3. Generar migración Alembic para las 3 tablas nuevas.
4. Crear repositorios (`SlotEncuentroRepository`, `InstanciaEncuentroRepository`, `GuardiaRepository`).
5. Crear schemas Pydantic v2 (request/response) para cada entidad.
6. Implementar `EncuentroService` con lógica de generación de instancias y export HTML.
7. Implementar `GuardiaService` con CRUD y filtros.
8. Crear routers `/api/v1/encuentros` y `/api/v1/guardias`.
9. Agregar permisos `encuentros:gestionar` y `guardias:registrar` al catálogo y asignarlos a roles.
10. Escribir tests (TDD estricto): test que falla → código mínimo → triangulación → refactor.

Rollback: `alembic downgrade -1` revierte la migración. Los datos de encuentros y guardias se perderían (soft-delete no aplica a schema).

## Open Questions

- **Q1**: ¿El export HTML debe usar un template Jinja2 configurable por tenant o un template fijo? → **Resolución**: template fijo por ahora (v1). Si un tenant requiere personalización, se aborda en un change futuro.
- **Q2**: ¿Las guardias deben soportar recurrencia semanal como los encuentros? → **Resolución**: No en v1. La KB define guardia como registro puntual con día y horario fijo, no como serie recurrente.
