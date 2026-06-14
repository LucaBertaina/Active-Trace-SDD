## Context

El sistema actual tiene estructura académica (Carrera, Cohorte, Materia) y calendarización de fechas académicas (FechaAcademica en C-14), pero no dispone de un repositorio centralizado para los programas oficiales de cada materia. La entidad `ProgramaMateria` (E16 en el modelo de datos) es necesaria para:

1. Centralizar la subida y consulta de programas de materia por carrera × cohorte.
2. Proveer trazabilidad documental (quién cargó qué programa y cuándo).
3. Servir como prerequisito para el módulo de liquidaciones (C-18), que necesita verificar la existencia del programa cargado.

Este diseño cubre exclusivamente `ProgramaMateria`. La funcionalidad de FechaAcademica ya fue implementada en C-14 y no forma parte del alcance.

## Goals / Non-Goals

**Goals:**
- Modelo ORM `ProgramaMateria` con `TimeStampedMixin` + `TenantScopedMixin` + soft delete.
- Repository tenant-scoped con filtros por `materia_id`, `carrera_id`, `cohorte_id`.
- Service con operaciones `crear` (con audit), `listar` (con filtros), `obtener` (por ID), `eliminar` (soft delete).
- Schema Pydantic para crear (`ProgramaMateriaCreate`) y responder (`ProgramaMateriaResponse`).
- Router REST bajo `/api/v1/programas` con guard `estructura:gestionar`.
- Migración Alembic que crea la tabla `programa_materia`.
- Constante de auditoría `AUDIT_PROGRAMA_MATERIA_CREAR`.
- Tests: modelo, repositorio, servicio, endpoints, multi-tenant isolation.

**Non-Goals:**
- No se implementa `actualizar` (update) — el programa se reemplaza subiendo uno nuevo (append-only documental). Si se necesita corregir, se crea un nuevo registro y se soft-deletea el anterior.
- No se implementa almacenamiento de archivos real — `referencia_archivo` es una referencia opaca al servicio de almacenamiento (S3, blob storage, etc.) que se integrará en un change futuro.
- No se implementa verificación de que exista programa para liquidaciones — eso es responsabilidad de C-18.
- No se toca FechaAcademica — ya implementado en C-14.

## Decisions

### D1 — Append-only sin update explícito
- **Decisión**: `ProgramaMateriaService` NO tiene método `actualizar()`. Para "corregir" un programa, se crea uno nuevo y se soft-deletea el anterior.
- **Por qué**: El programa de materia es un documento oficial. Cada carga es un evento de trazabilidad. Permitir edición rompe el registro histórico de qué versión estuvo vigente y cuándo.
- **Alternativa considerada**: Update con versionado automático. Se descartó porque introduce complejidad (números de versión, lógica de "vigente") que no se justifica para la primera iteración.

### D2 — `cargado_at` como campo directo (no derivado de `created_at`)
- **Decisión**: `cargado_at` es un campo `DateTime` con `default=func.now()` que se setea al crear, diferente de `created_at`.
- **Por qué**: `created_at` es la fecha de creación del registro en el sistema, que es siempre el momento actual. Pero en el futuro podría haber cargas batch o importaciones donde la fecha de carga efectiva difiera. Tener ambos campos permite esa flexibilidad sin romper el contrato. En la práctica, ambos coinciden.
- **Alternativa considerada**: Usar solo `created_at`. Se descartó porque `cargado_at` tiene semántica de dominio (cuándo se cargó el programa), mientras que `created_at` es infrastructural.

### D3 — `referencia_archivo` como `String(500)` nullable
- **Decisión**: Se permite `null` en `referencia_archivo` para soportar el caso de que se cree el registro del programa sin haber subido aún el archivo (ej: carga pendiente de aprobación).
- **Por qué**: Flexibilidad para flujos donde primero se registra el programa y luego se sube el archivo.
- **Alternativa considerada**: `NOT NULL`. Se descartó porque bloquea casos de uso donde la carga del archivo es asíncrona.

### D4 — FK con `ondelete=RESTRICT`
- **Decisión**: Las FKs a `materia.id`, `carrera.id`, `cohorte.id` usan `ondelete=RESTRICT`.
- **Por qué**: Si alguien intenta eliminar una materia/carrera/cohorte que tiene programas asociados, la BD lo rechaza. Esto es consistente con el resto del modelo (FechaAcademica usa RESTRICT).
- **Alternativa considerada**: `CASCADE` — se descartó porque un programa de materia es un documento oficial; no debería desaparecer automáticamente si se elimina la materia.

### D5 — Mismo router que FechaAcademica o router separado
- **Decisión**: Router separado `programas.py` en vez de agregar los endpoints al router de coloquios donde vive FechaAcademica.
- **Por qué**: `ProgramaMateria` es un agregado de dominio diferente (gestión documental vs calendarización académica). Mezclarlos en el mismo router viola el principio de separación por agregado.
- **Alternativa considerada**: Agregar al router de `estructura_academica.py`. Se descartó porque ese router maneja Carrera/Cohorte/Materia (catálogos), no documentos.

### D6 — Prefijo `/api/v1/programas`
- **Decisión**: Los endpoints usan prefix `/programas` (singular por convención interna, aunque el recurso es plural en otros routers como `/equipos`).
- **Por qué**: Consistencia con el nombre del agregado. Si en el futuro hay más recursos de "programas" (ej: programa de examen), se anidan bajo este namespace.

## Risks / Trade-offs

- **[Riesgo] Append-only puede generar duplicados si un usuario carga el mismo programa varias veces sin eliminar el anterior** → El `listar` devuelve solo no-eliminados por defecto (soft-delete). El service siempre crea un nuevo registro; el cliente frontend debe gestionar la UX de "reemplazar" (crear nuevo + eliminar viejo).
- **[Riesgo] `referencia_archivo` nullable puede generar huérfanos (registro sin archivo)** → El service valida que `titulo` sea requerido pero no `referencia_archivo`. Una tarea de limpieza (fuera de scope) podría recorrer registros con `referencia_archivo IS NULL` y notificar.
- **[Trade-off] Sin update, corregir un programa requiere dos operaciones** → Es intencional: preserva trazabilidad. Si el volumen de correcciones es alto, se puede reconsiderar en una iteración futura.
- **[Trade-off] Dependencia de C-06 (estructura académica)** → `ProgramaMateria` tiene FKs a `materia`, `carrera`, `cohorte`. C-06 ya está implementado y las tablas existen. No hay riesgo de bloqueo.
