## Why

C-09 `padron-ingesta-moodle` ya nos da la base: sabemos qué alumnos cursan cada materia. Pero sin calificaciones no podemos detectar atrasados, calcular rankings ni analizar rendimiento académico. Este change incorpora las calificaciones desde el LMS al modelo de datos de trace, junto con el umbral de aprobación configurable por materia. Es el prerrequisito directo de C-11 `analisis-atrasados-reportes` y del flujo central del PROFESOR.

## What Changes

- **Nuevos modelos** `Calificacion` (nota numérica o textual, `aprobado` derivado, origen Importado/Manual) y `UmbralMateria` (umbral_pct y valores aprobatorios por asignación docente).
- **`aprobado` como propiedad computada** (no almacenada): se deriva comparando `nota_numerica ≥ umbral_pct` (RN-01) o `nota_textual ∈ valores_aprobatorios` (RN-02) al momento de la consulta.
- **Import de calificaciones desde LMS** (F1.1): upload de archivo `.xlsx`/`.csv`, detección de columnas de actividades numéricas (RN-01: sufijo `(Real)`) y textuales (RN-02), preview con selección de actividades, confirmación de import.
- **Import de reporte de finalización** (F1.2): detecta TPs entregados según el LMS que aún no tienen calificación registrada.
- **Configuración de umbral por materia** (F2.1, RN-03): umbral default 60%, configurable por asignación (docente × materia × carrera × cohorte). `UmbralMateria` se vincula a `Asignacion`, no a `Materia` sola — cada docente puede tener su propio criterio.
- **Auditoría**: evento `CALIFICACIONES_IMPORTAR` en todas las operaciones de import y configuración de umbral.
- **Guard `calificaciones:importar`** en todos los endpoints de import/umbral.
- **Migración Alembic**: tablas `calificacion` y `umbral_materia`.

## Capabilities

### New Capabilities
- `calificacion-model`: Modelos `Calificacion` y `UmbralMateria` con soft-delete, tenant isolation, `aprobado` como propiedad computada.
- `umbral-materia-config`: CRUD de configuración de umbral por asignación, default 60%, valores aprobatorios para escalas textuales.
- `calificacion-import-xlsx`: Importación de calificaciones desde archivo `.xlsx`/`.csv` del LMS con detección de actividades (numéricas y textuales), preview y confirmación.
- `calificacion-finalizacion-import`: Importación de reporte de finalización del LMS para detectar entregas sin calificar.
- `calificacion-api`: Endpoints REST para CRUD de calificaciones, listar por materia/alumno, con guard `calificaciones:importar`.

### Modified Capabilities
- *(ninguna — es el primer módulo de calificaciones)*

## Impact

- **Backend**: nuevos archivos en `app/models/`, `app/schemas/`, `app/repositories/`, `app/services/`, `app/api/v1/routers/`.
- **Base de datos**: migración Alembic con tablas `calificacion` y `umbral_materia`.
- **Dependencias nuevas**: `openpyxl` ya agregado en C-09, reusable para parseo de archivos LMS (mismo formato que padrón).
- **C-09 dependecias**: `Calificacion` referencia `EntradaPadron` para identificar al alumno (cursando la materia).
