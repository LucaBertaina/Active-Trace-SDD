## Context

activia-trace ya cuenta con el padrón de alumnos por materia (C-09), pero no tiene calificaciones. Este change construye el modelo de calificaciones y umbrales que alimenta todo el análisis académico posterior (C-11 atrasados, C-12 comunicaciones).

El proyecto ya tiene implementados C-01 a C-09: foundation, tenancy, auth, RBAC, audit-log, estructura académica, usuarios/asignaciones, equipos docentes y padrón con import desde LMS. Existen los modelos `Materia`, `Asignacion`, `EntradaPadron`, el repositorio base con tenant isolation, el servicio de auditoría con la constante `AUDIT_CALIFICACIONES_IMPORTAR` ya definida en C-05, y el RBAC con `calificaciones:importar` disponible.

El import de archivos LMS reutiliza el parser de `openpyxl` ya incorporado en C-09 y las mismas convenciones de detección de columnas.

---

## Goals / Non-Goals

**Goals:**

- Modelo `Calificacion` con nota numérica o textual, `aprobado` computado (no almacenado), origen Importado/Manual.
- Modelo `UmbralMateria` vinculado a `Asignacion` (docente×materia×carrera×cohorte) con umbral_pct default 60% y valores aprobatorios para textuales.
- Import de calificaciones desde archivo `.xlsx`/`.csv` del LMS en dos pasos (preview → confirm), con detección de columnas numéricas por sufijo `(Real)` (RN-01) y textuales (RN-02).
- Import de reporte de finalización para detectar TPs entregados sin calificar (F1.2, RN-07, RN-08).
- Configuración de umbral por asignación (F2.1, RN-03).
- Migración Alembic con tablas `calificacion` y `umbral_materia`.
- Audit log con `CALIFICACIONES_IMPORTAR` en import y configuración de umbral.
- Guard `calificaciones:importar` en todos los endpoints de escritura.
- Soft-delete y tenant isolation en ambos modelos.

**Non-Goals:**

- Cómputo de alumnos atrasados (→ C-11).
- Ranking de actividades aprobadas (→ C-11).
- Notas finales agrupadas (→ C-11).
- Frontend de importación (→ C-22).
- Sincronización de calificaciones desde Moodle WS (se difiere a un change posterior; C-09 ya tiene `MoodleClient.get_grades` como esqueleto).

---

## Decisions

### D1 — `aprobado` como propiedad computada, no columna almacenada

| Alternativa | Veredicto |
|-------------|-----------|
| **Propiedad computada** — `aprobado` se calcula en tiempo de consulta comparando `nota_numerica ≥ umbral_pct` o `nota_textual ∈ valores_aprobatorios`. | ✅ **Elegido** |
| Columna almacenada — `aprobado` se escribe al insertar/actualizar la calificación y se recalcula si cambia el umbral. | Descartado: inconsistencia — si el docente cambia el umbral después de importar, las calificaciones existentes quedarían con `aprobado` desactualizado. |

**Implementación**: propiedad `@property` en el modelo ORM y campo calculado en el schema Pydantic de response (no en request). La lógica de negocio de derivación vive en `CalificacionService.aprobado(calificacion, umbral)`.

### D2 — `UmbralMateria` vinculado a `Asignacion`, no a `Materia`

El umbral no es global por materia: cada docente (asignación) puede tener su propio criterio de aprobación. La entidad `UmbralMateria` se linkea a:

- `asignacion_id` (FK → Asignacion) — quién define el umbral
- `materia_id` (FK → Materia) — desnormalizado para queries sin JOIN a Asignacion

Si no existe un `UmbralMateria` para la asignación del docente, se usa el default del sistema (60%, RN-03).

**Regla de resolución**: al consultar una calificación, el sistema busca:
1. `UmbralMateria` para la `asignacion_id` del docente que importó la calificación (origen=Importado).
2. Si no existe, usa umbral_pct=60 y valores_aprobatorios=["Satisfactorio", "Supera lo esperado"].

### D3 — Import de calificaciones: flujo en dos pasos (preview + confirm)

```
Paso 1: POST /api/v1/calificaciones/preview
  Body: multipart file (.xlsx/.csv) + materia_id
  Procesamiento:
    1. Detectar formato por extensión/content-type
    2. Parsear header → detectar columnas de actividad
       - Numéricas: columnas cuyo header termina en "(Real)" (RN-01)
       - Textuales: columnas con headers no numéricos detectados como actividades
       - Columnas fijas: Alumno, Apellido(s), Email (para match con EntradaPadron)
    3. Clasificar cada columna de actividad como "numerica" o "textual"
    4. Leer primeras 20 filas como preview con valores muestra
    5. Validaciones tempranas:
       - Sin actividades detectadas → error
       - Más de 5000 filas → warning (límite: 10000)
       - Columnas de alumno faltantes → error
  Response: {
    actividades_detectadas: [{nombre, tipo, valores_muestra}],
    total_filas,
    advertencias
  }

Paso 2: POST /api/v1/calificaciones/import
  Body: {
    materia_id,
    cohorte_id,
    actividades_seleccionadas: ["Act 1 (Real)", "Act 2 (Real)"],
    archivo_id (uuid del upload temporal)
  }
  Procesamiento:
    1. Re-procesar el archivo completo (solo columnas seleccionadas)
    2. Para cada fila:
       a. Buscar EntradaPadron activa para el email/alumno en esa materia×cohorte
       b. Si existe match, crear Calificacion con entrada_padron_id
       c. Si no existe match, saltar con warning
    3. Bulk insert de Calificacion (batch de 500)
    4. Audit: CALIFICACIONES_IMPORTAR con filas_afectadas
    5. Retornar resumen: importadas, saltadas, warnings
  Response: {
    total_importadas,
    total_saltadas,
    warnings
  }
```

**Match alumno**: se busca por email normalizado contra `EntradaPadron.email_hash` de la versión activa para (materia, cohorte).

### D4 — Import de reporte de finalización (F1.2)

```
POST /api/v1/calificaciones/preview-finalizacion
  Body: multipart file + materia_id
  Procesamiento:
    1. Parsear archivo (formato LMS de finalización)
    2. Detectar columnas de actividades finalizadas
    3. Cruzar con calificaciones existentes:
       - Actividades marcadas como "finalizadas" en el reporte
       - Sin calificación registrada en el sistema
    4. Identificar como "posibles TPs sin corregir" (RN-07, RN-08)
  Response: lista de {alumno, actividad, fecha_finalizacion}
```

**Scope**: solo actividades de escala textual (RN-08). Las numéricas sin nota equivalen a no entregado, no a pendiente de corrección.

### D5 — Configuración de umbral (F2.1)

```
POST /api/v1/umbrales
  Body: {
    asignacion_id,
    umbral_pct? (default 60),
    valores_aprobatorios? (default ["Satisfactorio", "Supera lo esperado"])
  }
  Efecto: crea o actualiza UmbralMateria para esa asignación.
  Guard: calificaciones:importar
  Audit: CALIFICACIONES_IMPORTAR

GET /api/v1/umbrales?asignacion_id=X
  Response: UmbralMateria configurado o default values si no existe

DELETE /api/v1/umbrales/{id}
  Efecto: soft-delete, vuelve al default del sistema.
  Guard: calificaciones:importar
  Audit: CALIFICACIONES_IMPORTAR
```

### D6 — Modelo de datos: Calificacion

```
Calificacion {
  id                : UUID       — PK
  tenant_id         : UUID       — FK → Tenant
  entrada_padron_id : UUID       — FK → EntradaPadron (alumno en la materia)
  materia_id        : UUID       — FK → Materia
  actividad         : texto      — nombre de la actividad evaluable
  nota_numerica     : decimal    — nulo si es textual (RN-01)
  nota_textual      : texto      — nulo si es numérica (RN-02)
  origen            : enum       — Importado | Manual
  importado_at      : fecha-hora — cuándo se importó
  cargado_por       : UUID       — FK → Usuario (quién importó/configuró)
  // Soft-delete heredado
}
```

**Restricción**: `nota_numerica` y `nota_textual` son mutuamente excluyentes (CHECK constraint: uno nulo, el otro no nulo).

### D7 — Modelo de datos: UmbralMateria

```
UmbralMateria {
  id                  : UUID       — PK
  tenant_id           : UUID       — FK → Tenant
  asignacion_id       : UUID       — FK → Asignacion
  materia_id          : UUID       — FK → Materia (denormalizado)
  umbral_pct          : entero     — default 60
  valores_aprobatorios: lista<texto> — valores textuales aprobatorios (JSONB)
  configurado_por     : UUID       — FK → Usuario
  // Soft-delete heredado
}
```

**Unicidad**: `(tenant_id, asignacion_id)` — un umbral por asignación.

### D8 — Permisos y scoping

| Endpoint | Guard |
|----------|-------|
| `POST /api/v1/calificaciones/preview` | `calificaciones:importar` |
| `POST /api/v1/calificaciones/import` | `calificaciones:importar` |
| `POST /api/v1/calificaciones/preview-finalizacion` | `calificaciones:importar` |
| `GET /api/v1/calificaciones` (por materia) | `calificaciones:importar` (propias) |
| `POST /api/v1/umbrales` | `calificaciones:importar` |
| `GET /api/v1/umbrales` | `calificaciones:importar` (propias) |
| `DELETE /api/v1/umbrales/{id}` | `calificaciones:importar` |

**Scoping**: PROFESOR ve solo calificaciones de materias donde tiene asignación vigente. COORDINADOR ve todas las del tenant. ADMIN acceso global.

---

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Archivo LMS con encoding desconocido o columnas incorrectas** | Preview obligatorio: el usuario ve qué actividades se detectaron antes de importar. Validación de columnas de alumno requeridas. |
| **Umbral desactualizado vs calificaciones históricas** | Como `aprobado` es computado, cambiar el umbral afecta retroactivamente todas las calificaciones. Esto es deseable: si el docente sube el umbral, los alumnos antes considerados aprobados ahora aparecen como no aprobados. |
| **Match alumno falla por email diferente entre padrón y calificaciones** | Se reporta como warning en el import. El docente puede vincular manualmente después (endpoint en C-09 para vincular `EntradaPadron` con `Usuario`). |
| **Race condition en import simultáneo** | Las inserciones se hacen en una misma transacción. El lock optimista a nivel de materia lo maneja el service (`SELECT ... FOR UPDATE` sobre las calificaciones de la materia). |
| **Volumen alto de calificaciones** | Una materia típica tiene ~30 alumnos × ~20 actividades = 600 calificaciones. Bulk insert de 500 es suficiente. Si hay materias con miles de alumnos, se ajusta el batch size. |

---

## Migration Plan

1. **Migración Alembic**: crear tablas `calificacion` y `umbral_materia`.
2. **Seed de valores por defecto**: `umbral_pct=60`, `valores_aprobatorios=["Satisfactorio", "Supera lo esperado"]` — se manejan como constantes en el código, no en DB.
3. **Deploy secuencial**: migración → nuevo código (backward compatible).
4. **Rollback**: `alembic downgrade -1` elimina ambas tablas.

---

## Open Questions

- **OQ-01**: ¿Necesitamos soporte para calificaciones con punto flotante (ej: 7.5) o solo enteros? Por ahora `Decimal` con precisión 2. El LMS exporta con decimales.
- **OQ-02**: ¿Qué ocurre si se re-importa el mismo archivo? Por ahora: upsert por (entrada_padron_id, actividad). Si existe, se actualiza. Esto permite re-importaciones del LMS sin duplicar.
- **OQ-03**: El reporte de finalización del LMS — ¿es un archivo separado o viene en el mismo export? Por ahora asumimos archivo separado. Se ajusta cuando tengamos el export real de Moodle.
