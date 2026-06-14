## Context

El módulo de Evaluaciones y Coloquios cubre la Épica 7 (F7.1–F7.5) más la funcionalidad de Fechas Académicas (F5.4) del producto. El flujo principal (FL-07) permite a PROFESORES convocar alumnos a evaluaciones finales, definir turnos con cupo, y a ALUMNOS reservar su lugar. COORDINADORES y ADMIN gestionan el ciclo completo y consultan resultados consolidados.

El proyecto actualmente tiene implementados:
- **C-06** (estructura académica): modelos `Materia`, `Carrera`, `Cohorte`.
- **C-07** (usuarios y asignaciones): modelos `Usuario`, `Asignacion`, repositorios, servicios y routers.
- **C-04** (RBAC): sistema de permisos finos con guards `require_permission`.
- **C-05** (audit-log): modelo `AuditLog` con registro de acciones.
- **C-13** (encuentros y guardias): modelo similar de gestión con slots e instancias.
- Permiso `evaluaciones:reservar` ya existe en migración 003 (ALUMNO, global alcance).

Este change se apoya en esas bases: las FKs apuntan a `Materia`, `Cohorte`, `Usuario`; los endpoints usan guards de permisos existentes; las acciones significativas se auditan.

## Goals / Non-Goals

**Goals:**
- Modelar `Evaluacion`, `TurnoEvaluacion`, `ReservaEvaluacion`, `ResultadoEvaluacion`, `FechaAcademica` y `PadronColoquio` con multi-tenancy row-level.
- Soportar el flujo completo FL-07: importar alumnos → crear convocatoria con turnos → reserva por ALUMNO → registro de resultados.
- Proveer panel de métricas consolidadas (total alumnos, instancias activas, reservas activas, notas registradas).
- Proveer CRUD de fechas académicas (F5.4) con listado tabular.
- Reutilizar permisos existentes (`estructura:gestionar`, `evaluaciones:reservar`, `calificaciones:importar`) sin crear nuevos.
- Asegurar aislamiento multi-tenant: `tenant_id` en cada tabla y filtro por defecto en repositorios.
- Asegurar que toda acción significativa quede registrada en AuditLog.

**Non-Goals:**
- Frontend UI para coloquios (se implementa en C-23 frontend-coordinacion).
- Integración directa con LMS para publicación de fechas (solo API REST).
- Notificaciones automáticas a alumnos cuando se crea/modifica una convocatoria.
- Sincronización bidireccional con Moodle para el estado de coloquios.
- Workflow de aprobación de resultados (el registro es directo por COORDINADOR/ADMIN).

## Decisions

### D1. TurnoEvaluacion como tabla separada con cupo máximo

**Decisión**: `TurnoEvaluacion` es una tabla separada con `cupo_maximo` y se deriva `cupos_ocupados` del conteo de `ReservaEvaluacion` activas.

**Alternativa considerada**: almacenar turnos como JSONB dentro de `Evaluacion`, o denormalizar `cupos_ocupados` como columna contador.

**Por qué**: tener una tabla separada permite consultas eficientes (listar turnos disponibles, contar reservas por turno) sin necesidad de deserializar JSON. Derivar `cupos_ocupados` del conteo evita problemas de sincronización (stale counter) y mantiene una única fuente de verdad. Si la performance es crítica en el futuro, se puede agregar un cache o columna denormalizada.

### D2. PadronColoquio como tabla puente alumno ↔ evaluacion

**Decisión**: Se crea `PadronColoquio` como tabla puente que relaciona `alumno_id` (FK → Usuario con rol ALUMNO) con `evaluacion_id`. Una entrada por alumno convocado.

**Alternativa considerada**: usar el padrón general (`VersionPadron`/`EntradaPadron`) y filtrar por materia.

**Por qué**: el padrón de coloquio es independiente del padrón general de cursada. Un alumno puede estar cursando pero no habilitado para coloquio (o viceversa). Una tabla dedicada es más explícita y evita acoplamiento con la lógica de versionado del padrón general. Además, permite importar alumnos incluso si no están registrados como usuarios del sistema (se resuelve por email/DNI en futuros cambios).

### D3. Cupo verificado al reservar, no al crear el turno

**Decisión**: la validación de cupo disponible se realiza en el servicio al momento de crear la `ReservaEvaluacion`, en una transacción con bloqueo optimista (`SELECT ... FOR UPDATE` sobre el turno).

**Alternativa considerada**: pre-validar en la capa HTTP y crear la reserva en otra transacción.

**Por qué**: entre la consulta y la inserción puede cambiar el cupo (race condition en alta concurrencia). Hacer ambas operaciones en una misma transacción con lock garantiza consistencia. La probabilidad de contención es baja (pocos alumnos reservando simultáneamente), por lo que un lock optimista es suficiente.

### D4. Reutilización de permisos existentes en vez de crear nuevos

**Decisión**: No se crean nuevos permisos. Se reutilizan:
- `estructura:gestionar` → CRUD de convocatorias, turnos, fechas académicas, importar convocados, registrar resultados.
- `evaluaciones:reservar` → ALUMNO auto-reserva (ya existe en migración 003).
- `calificaciones:importar` → registro batch de resultados (ya existe, PROFESOR con "propio").

**Alternativa considerada**: crear permisos específicos (`coloquios:gestionar`, `coloquios:resultados`).

**Por qué**: los permisos existentes cubren semánticamente las operaciones. Crear nuevos permisos requiere migración del catálogo, actualización de la matriz rol-permiso y coordinación con el frontend. La reutilización simplifica y acelera la implementación. Si en el futuro se necesita granularidad fina, se pueden crear permisos específicos sin breaking change.

### D5. ResultadoEvaluacion con nota_final como texto

**Decisión**: `nota_final` es un campo texto que acepta tanto valores numéricos ("8") como cualitativos ("Satisfactorio", "Aprobado").

**Alternativa considerada**: dos campos separados (`nota_numerica: decimal`, `nota_textual: texto`).

**Por qué**: coincide con el modelo de la KB (E14) y con `Calificacion` en C-10 que ya usa ambos campos. Sin embargo, para simplificar la implementación inicial y porque los coloquios suelen tener una nota final única (numérica o cualitativa, no ambas), se unifica en un solo campo texto. La validación del formato queda en el servicio (rechazar valores no permitidos).

### D6. FechaAcademica como tabla separada de Evaluacion

**Decisión**: `FechaAcademica` es una entidad separada de `Evaluacion`, aunque comparten atributos similares (materia, cohorte, tipo, etc.).

**Alternativa considerada**: unificar ambos modelos o hacer que `Evaluacion` herede de `FechaAcademica`.

**Por qué**: aunque conceptualmente relacionadas, tienen propósitos distintos. `FechaAcademica` es calendarización (solo fecha, sin turnos ni cupos), mientras que `Evaluacion` es una convocatoria operativa con turnos, reservas y resultados. Mantenerlas separadas evita acoplar dos conceptos que evolucionan independientemente. La KB las define como E14 y E15 respectivamente.

### D7. AuditLog: códigos de acción específicos

Se registran en AuditLog las siguientes acciones:
- `COLOQUIO_CONVOCATORIA_CREAR` — creación de convocatoria con turnos.
- `COLOQUIO_RESERVA_CREAR` — ALUMNO reserva turno.
- `COLOQUIO_RESERVA_CANCELAR` — ALUMNO cancela reserva.
- `COLOQUIO_RESULTADO_REGISTRAR` — registro batch de notas.
- `FECHA_ACADEMICA_CREAR` — creación de fecha académica.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| [R1] Race condition en reserva de turno con alta concurrencia (muchos alumnos reservando el último cupo) | Transacción con `SELECT ... FOR UPDATE` sobre el turno (D3). Si la contención es alta, migrar a cola de reservas FIFO. |
| [R2] Reutilizar `estructura:gestionar` puede dar permisos excesivos a roles que no deberían gestionar coloquios | Aceptado por diseño. Los roles que tienen `estructura:gestionar` (COORDINADOR, ADMIN) son precisamente quienes deben gestionar coloquios. Si un tenant necesita diferenciar, se agregan permisos específicos después. |
| [R3] `nota_final` como texto puede almacenar valores inconsistentes | El servicio debe validar el formato esperado (numérico vs cualitativo) según el tipo de evaluación. Se puede agregar un campo `tipo_nota` en el futuro. |
| [R4] Alumno sin cuenta de usuario no puede ser importado al padrón de coloquio | En v1, solo se importan alumnos que ya existen como Usuario con rol ALUMNO. En una versión futura se puede permitir importar por email/DNI y crear la cuenta automáticamente. |
| [R5] La migración 011 es grande (6 tablas nuevas + enums) | Se genera con `alembic revision --autogenerate` para minimizar errores. Se verifica el SQL generado antes de aplicar. |

## Migration Plan

1. Agregar enums `TipoEvaluacion` y `EstadoReserva` a `app/models/enums.py`.
2. Crear modelos: `Evaluacion`, `TurnoEvaluacion`, `ReservaEvaluacion`, `ResultadoEvaluacion`, `FechaAcademica`, `PadronColoquio` con sus mixins.
3. Actualizar `app/models/__init__.py`.
4. Generar migración Alembic con `alembic revision --autogenerate -m "011_add_evaluaciones_coloquios"`.
5. Verificar el SQL generado (revisar tipos, FKs, unique constraints).
6. Crear repositorios para cada modelo.
7. Crear schemas Pydantic v2 (request/response) para cada entidad.
8. Implementar `EvaluacionService` con lógica de:
   - Crear convocatoria (Evaluacion + TurnoEvaluacion)
   - Importar alumnos (PadronColoquio)
   - Listar convocatorias con métricas
   - Reservar/cancelar turno (con verificación de cupo)
   - Registrar resultados (batch)
   - Panel de métricas consolidadas
   - Agenda de reservas
9. Implementar `FechaAcademicaService` con CRUD.
10. Crear router `/api/v1/coloquios` con todos los endpoints.
11. Escribir tests (TDD estricto): test que falla → código mínimo → triangulación → refactor.

Rollback: `alembic downgrade -1` revierte la migración. Los datos de evaluaciones se pierden (soft-delete no aplica a schema).

## Open Questions

- **Q1**: ¿El registro de resultados debe validar que el alumno tenga una reserva activa en la evaluación? → **Resolución**: Sí, por consistencia. Un alumno sin reserva activa no puede tener resultado registrado. El servicio lo valida contra `ReservaEvaluacion`.
- **Q2**: ¿Los turnos deben generarse automáticamente al crear la convocatoria o el usuario los define manualmente? → **Resolución**: El usuario los define manualmente en el body (F7.3: "definiendo los días y cupos disponibles"). El servicio crea los `TurnoEvaluacion` en la misma transacción.
- **Q3**: La vista de agenda consolidada, ¿debe incluir reservas de todas las convocatorias o filtrar por defecto? → **Resolución**: Incluye todas las reservas activas del tenant, con filtros opcionales por materia, rango de fechas y estado.
