## Context

activia-trace ya cuenta con el modelo `Asignacion` y su CRUD individual (`AsignacionService` + `AsignacionRepository` + router `asignaciones.py`) implementados en C-07. Los COORDINADOR/ADMIN pueden crear, listar, actualizar y eliminar asignaciones una por una.

Sin embargo, la gestión de **equipos docentes completos** —vista consolidada del docente, asignación masiva, clonación entre períodos, modificación de vigencia global y exportación— requiere operaciones de orquestación que operan sobre conjuntos de asignaciones como una unidad. Estas operaciones no son mero CRUD individual.

Este diseño define la arquitectura para extender el backend con capacidades de equipo sin romper el CRUD existente.

## Goals / Non-Goals

**Goals:**
- Proveer endpoint `GET /api/v1/equipos/mis-equipos` para que un docente vea sus asignaciones con filtros
- Proveer endpoint `POST /api/v1/equipos/asignacion-masiva` para asignación batch de N docentes
- Proveer endpoint `POST /api/v1/equipos/clonar` para duplicar equipo entre cohortes (RN-12)
- Proveer endpoint `PATCH /api/v1/equipos/{equipo_id}/vigencia` para modificar fechas de todo un equipo
- Proveer endpoint `GET /api/v1/equipos/{equipo_id}/exportar` para descarga .xlsx
- Auditoría de todas las operaciones de escritura con código `ASIGNACION_MODIFICAR`
- Nuevo permiso `equipos:ver` para lectura de equipos (independiente de `equipos:asignar`)

**Non-Goals:**
- No se modifica el CRUD individual existente en `asignaciones.py`
- No se cambia el modelo `Asignacion` (no se agregan columnas ni migraciones)
- No se implementa UI frontend (solo API)
- No se implementa paginación avanzada (basta con limit/offset actual)
- No se implementa autocompletado de docentes (RN-30 — es frontend, backlog para UI)

## Decisions

### D1 — Nuevo `EquipoService` vs extender `AsignacionService`

**Decisión:** Nuevo `EquipoService` en `app/services/equipo_service.py`.

**Alternativa considerada:** Extender `AsignacionService` con métodos de equipo.

**Razón:**
- Las operaciones de equipo son **orquestación de alto nivel** (mis-equipos, clonar, exportar) que pueden componer múltiples llamadas a repositorio y a otros servicios. Mezclarlas con CRUD individual viola el principio de Single Responsibility.
- `AsignacionService` ya tiene 171 LOC. Las nuevas operaciones agregan ~250 LOC más, superando el límite de 500 LOC por archivo.
- `EquipoService` depende de `AsignacionRepository` y de `AsignacionService` (para operaciones individuales si necesita composición), manteniendo la jerarquía clara: equipo → asignación.

**Flujo de dependencias:**
```
EquipoService → AsignacionService (para consultas individuales)
              → AsignacionRepository (para batch/queries de equipo)
Router equipos.py → EquipoService
```

### D2 — Extender `AsignacionRepository` vs nuevo repositorio

**Decisión:** Extender `AsignacionRepository` existente con nuevos métodos.

**Alternativa considerada:** Nuevo `EquipoRepository`.

**Razón:**
- Todos los métodos nuevos operan sobre la misma tabla `asignacion`. Crear otro repositorio para la misma entidad es confuso y duplica la inyección de tenant scope.
- `AsignacionRepository` tiene 136 LOC actualmente. Los métodos nuevos (~100 LOC) no exceden el límite de 500.
- Los métodos existentes (`get_many_with_filters`, `get_by_usuario`) se reutilizan.

**Métodos a agregar:**
- `get_equipo(materia_id, carrera_id, cohorte_id)` — recupera todas las asignaciones de un equipo
- `batch_create(asignaciones: list[Asignacion])` — bulk insert en una transacción
- `update_vigencia_equipo(materia_id, carrera_id, cohorte_id, desde, hasta)` — update masivo de fechas
- `cohorte_id` filter en `get_many_with_filters()` — necesario para F4.2 y F4.3

### D3 — Identificación de "equipo" compuesta

**Decisión:** Un equipo se identifica por la tupla `(tenant_id, materia_id, carrera_id, cohorte_id)`. No existe una entidad `Equipo` separada.

**Razón:**
- No hay una entidad de negocio "equipo" en el modelo de datos actual ni en la KB (§E5). El equipo es el **conjunto de asignaciones** que comparten ese contexto académico.
- Crear una entidad separada sería sobre-ingeniería y requeriría migración.
- La tupla es única por definición del dominio: una materia×carrera×cohorte define un equipo docente.

**Para endpoints que reciben `equipo_id` (F4.6):** el path usa `{materia_id}/{carrera_id}/{cohorte_id}` en lugar de un UUID ficticio.

### D4 — Nuevo permiso `equipos:ver`

**Decisión:** Se crea un permiso `equipos:ver` para operaciones de solo lectura sobre equipos (F4.2 — mis-equipos, F4.7 — exportar).

**Razón:**
- Actualmente `equipos:asignar` protege tanto lectura como escritura. Pero PROFESOR/TUTOR/NEXO necesitan ver "mis equipos" (F4.2) sin poder modificar asignaciones.
- `equipos:ver` se asigna a PROFESOR, TUTOR, NEXO, COORDINADOR, ADMIN.
- `equipos:asignar` se asigna solo a COORDINADOR y ADMIN (ya existente).

### D5 — Nuevo router separado para endpoints de equipo

**Decisión:** Nuevo archivo `app/api/v1/routers/equipos.py` con prefix `/equipos`.

**Razón:**
- Los endpoints de equipo son conceptualmente distintos del CRUD individual de asignaciones.
- Mantiene el límite de 500 LOC por archivo.
- Se registra en `__init__.py` como `equipos_router`.

### D6 — Exportación a .xlsx con openpyxl

**Decisión:** Usar `openpyxl` para generar el .xlsx de exportación.

**Alternativa considerada:** `xlsxwriter` (solo escritura, más rápido), `csv` (más simple).

**Razón:**
- El skill `.agents/skills/xlsx/` está disponible en el proyecto.
- `openpyxl` permite formato de celdas (encabezados con estilo, autoajuste de columnas) que da un archivo más presentable.
- La cantidad de datos a exportar (equipo docente, típicamente <50 registros) no justifica la performance de `xlsxwriter`.
- Ya es una dependencia común en proyectos Python.

**Implementación:** Helper en `EquipoService._generar_xlsx_equipo()` que construye el workbook con una hoja "Equipo Docente" y columnas: Docente, Rol, Materia, Carrera, Cohorte, Comisiones, Desde, Hasta, Estado.

### D7 — Transaccionalidad en asignación masiva

**Decisión:** La asignación masiva (F4.4) se ejecuta en una sola transacción. Si alguna inserción falla (FK violation, constraint), toda la operación hace rollback.

**Razón:**
- Consistencia: no pueden quedar asignaciones huérfanas si falla la mitad del batch.
- Es el comportamiento esperado por COORDINADOR/ADMIN: "asigno estos 10 docentes" es una operación atómica.

### D8 — Clonación de equipo por cohorte (RN-12)

**Decisión:** La clonación duplica solo las asignaciones **vigentes** del origen, actualizando `desde`/`hasta` a los nuevos valores proporcionados. Las asignaciones vencidas no se clonan.

**Razón:**
- RN-12 explícitamente dice "duplica todas las asignaciones de un equipo". Pero tiene más sentido clonar solo las vigentes: si un docente ya no está en el equipo, no debería clonarse al nuevo período.
- Las fechas `desde`/`hasta` son parámetros del request (nuevo período), no se copian del origen.

**Validaciones pre-clonación:**
- El equipo origen debe existir (al menos una asignación vigente)
- El equipo destino no debe tener ya asignaciones (opcional — se puede permitir merge? Se decide **no permitir merge**: si el destino ya tiene asignaciones, se rechaza con 409 Conflict)

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **R1 — Consistencia batch**: Si en asignación masiva un `usuario_id` no existe, toda la transacción falla | Validar usuarios antes del insert. Hacer una query `SELECT id FROM user WHERE id IN (...)` y devolver 422 con los IDs inválidos antes de insertar. |
| **R2 — Rendimiento batch grande**: Asignar 100+ docentes en una transacción puede ser lento | El caso típico es ≤50 docentes. Si se escala, considerar chunk-size. No se optimiza prematuramente. |
| **R3 — Clonación duplicada**: Si el usuario hace clic dos veces, se crean asignaciones duplicadas en destino | Hacer validación pre-clonación: si ya existen asignaciones con la misma tupla `(usuario_id, materia_id, carrera_id, cohorte_id)` en destino, rechazar con 409. |
| **R4 — Exportación de datos PII**: El .xlsx puede contener nombres de docentes | El archivo se sirve autenticado y autorizado (`equipos:ver`). Es el mismo nivel de acceso que ver los datos en pantalla. |
| **R5 — `cohorte_id` como filtro público en `GET /asignaciones/`**: Si se expone sin control, podría filtrar datos entre cohortes | Ya hay tenant scope. El filtro adicional no cambia el nivel de seguridad. |

## Open Questions

1. **`equipo_id` en F4.6 — formato de path**: Se usa `{materia_id}/{carrera_id}/{cohorte_id}` por ser una tupla compuesta. ¿O prefieren un query param compuesto? Se define path param por ser REST-semántico (identifica un recurso).
2. **Exportar vía streaming**: Para equipos grandes, ¿usar `StreamingResponse` o escribir a disco temporal? Por ahora, respuesta directa con `openpyxl` en memoria (< 50 registros, negligible).
3. **Permiso `equipos:ver` para NEXO**: Confirmar que NEXO debe tener acceso a mis-equipos aunque su rol principal es administrativo. Según KB, F4.2 incluye NEXO como destinatario. Se incluye.
