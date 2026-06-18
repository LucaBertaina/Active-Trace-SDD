# admin-panel-auditoria Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Dashboard de métricas de auditoría

El sistema SHALL mostrar un dashboard con indicadores clave de actividad del sistema.

#### Scenario: Dashboard carga todos los indicadores
- **WHEN** el usuario con permiso `auditoria:ver` navega a `/admin/auditoria`
- **THEN** el sistema ejecuta en paralelo 4 queries:
  - GET `/api/v1/auditoria/acciones-por-dia` — acciones agrupadas por día
  - GET `/api/v1/auditoria/estado-comunicaciones` — distribución de estados de comunicación
  - GET `/api/v1/auditoria/interacciones` — uso por docente×materia
  - GET `/api/v1/auditoria/ultimas-acciones?limit=10` — últimas 10 acciones
- **THEN** cada sección se renderiza independientemente con su propio estado de carga

#### Scenario: Carga progresiva
- **WHEN** una query falla
- **THEN** esa sección muestra un Alert de error
- **THEN** las demás secciones se renderizan normalmente

#### Scenario: Dashboard con filtros de fecha
- **WHEN** el usuario selecciona un rango de fechas (desde/hasta)
- **THEN** el sistema agrega los parámetros `desde` y `hasta` a todas las queries
- **THEN** el sistema actualiza todas las secciones

### Requirement: Acciones por día (gráfico)

El sistema SHALL mostrar un gráfico de acciones del sistema agrupadas por día.

#### Scenario: Visualización
- **WHEN** el dashboard carga acciones-por-día exitosamente
- **THEN** el sistema muestra un gráfico de barras (usando divs con Tailwind) con la cantidad de acciones por día
- **THEN** el eje X muestra las fechas, el eje Y la cantidad de acciones

### Requirement: Estado de comunicaciones (tabla)

El sistema SHALL mostrar una tabla del estado de las comunicaciones por docente y materia.

#### Scenario: Tabla cargada
- **WHEN** el dashboard carga estado-comunicaciones exitosamente
- **THEN** el sistema muestra una tabla con: docente, materia, Pendientes, Enviados, Errores, Totales

### Requirement: Últimas acciones (timeline)

El sistema SHALL mostrar una lista de las últimas acciones registradas en el sistema.

#### Scenario: Timeline cargada
- **WHEN** el dashboard carga últimas-acciones exitosamente
- **THEN** el sistema muestra una lista con: fecha_hora, actor, acción, detalle resumido

### Requirement: Log completo de auditoría

El sistema SHALL mostrar el log completo de auditoría con filtros avanzados.

#### Scenario: Log con filtros
- **WHEN** el usuario navega a `/admin/auditoria/log`
- **THEN** el sistema muestra una barra de filtros: rango de fechas (desde/hasta), materia (selector), actor (selector/búsqueda)
- **THEN** el sistema llama a GET `/api/v1/auditoria/ultimas-acciones?desde=:d&hasta=:h&materia_id=:m&actor_id=:a&limit=:n`
- **THEN** el sistema muestra una tabla paginada con: fecha_hora, actor, acción, materia (si aplica), detalle, ip

#### Scenario: Log sin filtros
- **WHEN** el usuario carga el log sin aplicar filtros
- **THEN** el sistema llama a GET `/api/v1/auditoria/ultimas-acciones?limit=200`
- **THEN** el sistema muestra las últimas 200 acciones

#### Scenario: Paginación en log
- **WHEN** el usuario cambia el límite de resultados
- **THEN** el sistema actualiza el parámetro `limit` y vuelve a consultar

