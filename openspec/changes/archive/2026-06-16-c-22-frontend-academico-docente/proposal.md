## Why

Tras tener el shell funcional del SPA (login, layout, guards) desde C-21, necesitamos construir la funcionalidad académica central del perfil PROFESOR: el flujo FL-02 que cubre importación de calificaciones, configuración de umbral, análisis de atrasados y reportes, detección de entregas sin corregir, comunicación con estudiantes, y monitores de seguimiento. Sin esto, trace no puede cumplir su propósito como plataforma de gestión académica y trazabilidad.

## What Changes

Se agrega el módulo `features/academico/` con las siguientes capacidades:

1. **Lista de comisiones**: página que lista las materias/comisiones del profesor autenticado
2. **Importación de calificaciones**: upload de archivo xlsx/csv, preview de actividades, selección de cuáles incluir, confirmación de importación
3. **Configuración de umbral de aprobación**: slider de porcentaje (default 60%), lectura/escritura vía API
4. **Análisis académico**: vista con tabs que muestra atrasados, ranking de aprobados, notas finales agrupadas y reportes rápidos (métricas + gráficos)
5. **Entregas sin corregir**: upload de reporte de completitud, tabla de cruzada, exportación descargable
6. **Comunicación con atrasados**: selector de estudiantes, preview de mensaje, envío y tracking en tiempo real vía polling
7. **Monitores de seguimiento** (tutor/profesor): vista filtrable del estado de actividad de estudiantes

Se agregan nuevas rutas protegidas por `PermissionGuard` bajo `/app/academico/`.

## Capabilities

### New Capabilities

- `comision-list`: Listado de comisiones (materias + cohortes) asignadas al profesor autenticado, con navegación a la vista detalle de cada comisión
- `importar-calificaciones`: Flujo de importación de calificaciones desde archivo xlsx/csv — upload, preview de actividades detectadas, selección de inclusión, confirmación de importación con feedback de resultado
- `umbral-aprobacion`: Configuración del porcentaje de aprobación por comisión — slider visual con default 60%, lectura del valor actual al cargar, actualización vía API
- `analisis-academico`: Vista unificada con tabs para consultar atrasados (alumnos por debajo del umbral + actividades faltantes), ranking de aprobados (ordenado por cantidad de actividades aprobadas), notas finales agrupadas (cálculo por alumno) y reportes rápidos (métricas consolidadas con gráficos Recharts)
- `entregas-sin-corregir`: Detección de entregas sin corregir — upload de reporte de completitud, tabla de cruzada con calificaciones, exportación del listado como archivo descargable
- `comunicacion-atrasados`: Comunicación saliente con estudiantes atrasados — selector multiselect de alumnos, preview del mensaje, envío a cola, tracking de estado (Pending→Send→OK/Fail) con polling cada 5s
- `monitoreo-estudiantes`: Vista de monitoreo para tutor/profesor con tabla filtrable del estado de actividad de estudiantes por comisión

### Modified Capabilities

_(Ninguna — es el primer frontend de features académicas, no modifica capabilities existentes)_

## Impact

- **Frontend**: Nuevo directorio `frontend/src/features/academico/` con components, hooks, services, types y pages
- **Routing**: Nuevas rutas en React Router bajo `/app/academico/` protegidas por `AuthGuard` + `PermissionGuard`
- **Dependencias nuevas**: `react-dropzone` (file upload), `recharts` (gráficos), `xlsx` (parseo Excel)
- **API Service Layer**: Nuevo `academico-service.ts` con llamadas a los endpoints de C-10, C-11 y C-12
- **Cash de TanStack Query**: Nuevos query keys con patrón `["comisiones"]`, `["analisis", materiaId]`, `["comunicacion", id]`
