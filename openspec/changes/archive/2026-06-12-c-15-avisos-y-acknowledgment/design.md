## Context

Activia-trace necesita un **tablón de avisos interno** (no emails) para comunicación institucional urgente o informativa. Los avisos se publican dentro del sistema, son visibles según el alcance configurado y opcionalmente requieren confirmación de lectura.

El módulo de comunicaciones existente (`comunicacion-model`) gestiona **emails salientes** con cola de aprobación y estados de dispatch. Este nuevo módulo de avisos es ortogonal: es contenido visible dentro de la plataforma, no enviado externamente. Ambos conviven sin acoplarse.

Los permisos `avisos:publicar` y `avisos:confirmar` ya están seedeados (migración 003). Los modelos de datos están especificados en KB (E13). Este change implementa desde los modelos ORM hasta la API REST.

**Estado actual**: Migración más reciente es `8724d736fd08_011_add_evaluaciones_coloquios.py`. La migración 012 será la de este change.

## Goals / Non-Goals

**Goals:**

- Modelos ORM para `Aviso` y `AcknowledgmentAviso` con multi-tenancy row-level, soft-delete, UUID PK
- Enums `AlcanceAviso` (Global/PorMateria/PorCohorte/PorRol) y `SeveridadAviso` (Info/Advertencia/Crítico)
- Repositorio `AvisoRepository` con CRUD tenant-scoped + consulta de visibilidad segmentada
- Servicio `AvisoService` con lógica de publicación, validación de ventana de vigencia (RN-18), segmentación de audiencia (RN-20)
- Endpoints REST:
  - Publicar/actualizar/eliminar avisos (`avisos:publicar`)
  - Listar avisos visibles para el usuario autenticado (filtrado por alcance + contexto + rol + vigencia)
  - Confirmar lectura de un aviso (`avisos:confirmar`)
- Constantes de auditoría `AUDIT_AVISO_PUBLICAR` y `AUDIT_AVISO_CONFIRMAR`
- Migración Alembic 012 con tablas `aviso` y `acknowledgment_aviso`
- Schemas Pydantic v2 con `extra='forbid'` para request/response
- Cobertura de tests ≥80% líneas, ≥90% reglas de negocio

**Non-Goals:**

- Interfaz frontend (se implementa en change futuro)
- Notificaciones push ni emails al publicar un aviso
- Expiración de acknowledgment (no hay tiempo límite para confirmar)
- Edición o eliminación de acknowledgments (append-only)
- Archivo adjunto ni imágenes en el cuerpo del aviso
- Comentarios o respuestas a avisos

## Decisions

### D1. Severidad afecta SOLO ordenamiento y presentación visual (no comportamiento automático)

**Context**: PA-16 pregunta si la severidad debe forzar `requiere_ack=true` automáticamente cuando es Crítico.

**Decisión**: La severidad es un atributo **informativo/de presentación**. No modifica comportamiento automático. El publicador decide explícitamente si el aviso requiere acknowledgment mediante el campo booleano `requiere_ack`. La severidad:
- Determina el orden de presentación: Crítico → Advertencia → Info (ascendente por `orden`, luego por severidad, luego por `inicio_en` DESC)
- Provee contexto visual al frontend (color/icono)

**Alternativa considerada**: Severidad Crítico fuerza `requiere_ack=true` automáticamente. Se descarta porque hay casos de uso donde un aviso Crítico es meramente informativo (ej: "suspensión de actividades") y no necesita confirmación individual. Además, introduce side-effects implícitos que violan el Principio de Menor Sorpresa.

### D2. Visibilidad se computa en backend con query SQL (no en aplicación)

**Context**: La lista de avisos visibles debe filtrarse por alcance, contexto del usuario (materias, cohorte, roles) y vigencia.

**Decisión**: Toda la lógica de visibilidad vive en `AvisoRepository` como una única query SQL con condiciones dinámicas. No se traen todos los avisos para filtrar en memoria. La query base es:

```
WHERE tenant_id = :tenant_id
  AND activo = true
  AND deleted_at IS NULL
  AND inicio_en <= NOW()
  AND (fin_en IS NULL OR fin_en >= NOW())
  AND (
    alcance = 'Global'
    OR (alcance = 'PorMateria' AND materia_id IN (:user_materias))
    OR (alcance = 'PorCohorte' AND cohorte_id IN (:user_cohortes))
    OR (alcance = 'PorRol' AND (:rol_destino IS NULL OR rol_destino IN (:user_roles)))
  )
ORDER BY CASE severidad
  WHEN 'Critico' THEN 0
  WHEN 'Advertencia' THEN 1
  WHEN 'Info' THEN 2
END, orden ASC, inicio_en DESC
```

**Alternativa considerada**: Filtrar en Python post-query. Se descarta por ineficiente — la tabla de avisos puede crecer significativamente en un tenant con muchos años de operación.

### D3. `rol_destino` nullable con semántica "todos los roles"

**Context**: En alcance PorRol, el publicador puede querer dirigir el aviso a uno o varios roles específicos, o a todos.

**Decisión**: `rol_destino` es nullable. `NULL` = "visible para todos los roles que matcheen el alcance". Si se especifica, solo los usuarios con al menos uno de los roles listados verán el aviso. Se almacena como `String` con nombres de rol separados por coma (ej: "PROFESOR,TUTOR").

**Alternativa considerada**: Tabla puente `aviso_rol_destino`. Se descarta por over-engineering — la cardinalidad máxima de roles es 7, una lista separada por comas es suficiente para este caso de uso y evita joins adicionales en la query de visibilidad.

### D4. Acknowledgment append-only sin desconfirmación

**Context**: Un usuario confirma lectura de un aviso. No hay necesidad de "desconfirmar".

**Decisión**: `AcknowledgmentAviso` es append-only. Una vez confirmado, no se puede eliminar ni modificar. Si el usuario vuelve a solicitar confirmación (POST duplicado), se retorna success silenciosamente (idempotente). Esto es intencional: en el frontend, el botón de confirmar desaparece tras la primera confirmación.

### D5. Router en `app/api/v1/routers/avisos.py` independiente

**Context**: Existe `comunicaciones.py` para el módulo de comunicaciones salientes. Los avisos son un dominio distinto.

**Decisión**: Router separado en `avisos.py`, registrado en `__init__.py` como `avisos_router`. Prefix `/api/v1/avisos`. Permite mantener responsabilidades separadas y aplicar permisos específicos por endpoint.

### D6. AcknowledgmentAviso NO hereda `TenantScopedMixin` directamente

**Context**: `AcknowledgmentAviso` tiene `aviso_id` FK → `Aviso`, y `Aviso` ya tiene `tenant_id`. Agregar `tenant_id` en `AcknowledgmentAviso` es redundante si siempre se accede vía `Aviso`.

**Decisión**: `AcknowledgmentAviso` NO incluye `TenantScopedMixin`. No tiene `tenant_id` propio. El tenant se deriva del `Aviso` padre. El repositorio siempre filtra por `Aviso.tenant_id` cuando opera sobre acknowledgments. Esto simplifica el modelo y evita datos duplicados.

**Alternativa considerada**: Incluir `TenantScopedMixin`. Se descarta porque introduce redundancia y riesgo de inconsistencia (tenant_id en acknowledgment distinto al del aviso padre). La derivación es trivial vía join.

## Risks / Trade-offs

- **[R1] Performance de query de visibilidad**: La query combina múltiples condiciones OR con IN lists y window de fechas. Con muchos avisos activos y muchos usuarios, puede degradarse.
  **Mitigación**: Índices compuestos en `(tenant_id, activo, deleted_at, inicio_en, fin_en)` y `(alcance, tenant_id)`. Monitorear con EXPLAIN ANALYZE en staging.

- **[R2] Crecimiento de `AcknowledgmentAviso`**: Si hay muchos avisos que requieren ack, esta tabla crece linealmente con (avisos × usuarios).
  **Mitigación**: Es una tabla liviana (UUID + UUID + timestamp, sin índices pesados). PostgreSQL maneja millones de filas sin problema. Si el tamaño crítico se alcanza, se puede particionar por mes.

- **[R3] `rol_destino` como string CSV**: No hay integridad referencial ni validación a nivel DB de que los roles escritos existan.
  **Mitigación**: Validación en el service al crear/actualizar — verificar que cada rol en la lista exista en la tabla `rol`. No se justifica una tabla puente para 7 roles.

- **[R4] Visibilidad y borrado suave**: Si un aviso se soft-deletea (`deleted_at` set), los usuarios que ya lo confirmaron pierden el registro de su acknowledgment.
  **Mitigación**: Los acknowledgments persisten aunque el aviso se elimine. La query de visibilidad excluye avisos con `deleted_at IS NOT NULL`, pero los acknowledgments se mantienen como registro histórico de auditoría.

- **[R5] Avisos sin fin_en**: Si `fin_en` es NULL, el aviso es visible indefinidamente. El publicador debe desactivarlo manualmente (`activo = false`) o setear `fin_en`.
  **Mitigación**: Documentado como comportamiento esperado. La UI debe advertir al publicador si publica un aviso sin fecha de fin.

## Migration Plan

1. Crear migración Alembic 012 `012_add_aviso_and_acknowledgment_aviso.py` (revises: `8724d736fd08`)
2. La migración crea:
   - Tabla `aviso` con todas las columnas, FKs (tenant, materia, cohorte, usuario), CHECK constraint para alcance consistente (materia_id not null solo si alcance=PorMateria, cohorte_id not null solo si alcance=PorCohorte), índices compuestos
   - Tabla `acknowledgment_aviso` con FKs (aviso, usuario), unique constraint `(aviso_id, usuario_id)` para evitar confirmaciones duplicadas
   - Enum types `alcance_aviso` y `severidad_aviso`
3. Rollback: `alembic downgrade -1` elimina ambas tablas y enum types

## Open Questions

- ~~**PA-16**: ¿La severidad Crítico fuerza `requiere_ack=true`?~~ Resuelto en D1: No.
