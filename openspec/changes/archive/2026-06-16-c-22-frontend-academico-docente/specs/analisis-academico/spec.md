## ADDED Requirements

### Requirement: Profesor puede ver alumnos atrasados
El sistema SHALL mostrar una tabla de alumnos que están por debajo del umbral de aprobación, incluyendo actividades faltantes. Los datos SHALL obtenerse de `GET /api/v1/materias/{materiaId}/atrasados` y mostrarse en una DataTable con columnas: Legajo, Nombre, % de actividades aprobadas, Actividades faltantes (lista), Última actividad. La tabla SHALL tener sorting por columna y filas expandibles para ver detalle.

#### Scenario: Tabla de atrasados cargada
- **WHEN** el profesor abre el tab "Resultados" y hace clic en sub-tab "Atrasados"
- **THEN** se muestra la DataTable con los alumnos atrasados ordenados por % de aprobación ascendente

#### Scenario: Sin atrasados
- **WHEN** todos los alumnos están por encima del umbral
- **THEN** se muestra "No hay alumnos atrasados" con badge verde

#### Scenario: Expandir fila de atrasado
- **WHEN** el profesor hace clic en una fila expandible
- **THEN** se muestra detalle de actividades del alumno: nombre de actividad, nota, fecha, estado (aprobado/desaprobado)

#### Scenario: Error al cargar atrasados
- **WHEN** la API falla
- **THEN** se muestra mensaje de error con botón "Reintentar"

### Requirement: Profesor puede ver ranking de actividades aprobadas
El sistema SHALL mostrar una tabla ordenada (descendente) por cantidad de actividades aprobadas por alumno. Los datos SHALL obtenerse de `GET /api/v1/materias/{materiaId}/ranking`.

#### Scenario: Ranking cargado
- **WHEN** el profesor selecciona el sub-tab "Ranking"
- **THEN** se muestra DataTable con columnas: Posición, Legajo, Nombre, Actividades aprobadas, % del total

#### Scenario: Ranking con datos
- **WHEN** hay datos de ranking disponibles
- **THEN** las primeras 3 posiciones tienen highlight visual (oro/plata/bronce)

### Requirement: Profesor puede ver notas finales agrupadas
El sistema SHALL mostrar el cálculo de notas finales agrupadas por alumno. Los datos SHALL obtenerse de `GET /api/v1/materias/{materiaId}/notas-finales`.

#### Scenario: Notas finales cargadas
- **WHEN** el profesor selecciona el sub-tab "Notas Finales"
- **THEN** se muestra DataTable con columnas: Legajo, Nombre, Nota Final (numérica), Estado (Aprobado/Desaprobado), y un indicador visual de color

#### Scenario: Notas finales con estado visual
- **WHEN** un alumno tiene nota final >= umbral
- **THEN** el estado muestra "Aprobado" en badge verde
- **WHEN** un alumno tiene nota final < umbral
- **THEN** el estado muestra "Desaprobado" en badge rojo

### Requirement: Profesor puede ver reportes rápidos
El sistema SHALL mostrar métricas consolidadas en formato de tarjetas (shadcn Card) y gráficos (Recharts). Los datos SHALL obtenerse de `GET /api/v1/materias/{materiaId}/reportes`.

#### Scenario: Reportes cargados
- **WHEN** el profesor selecciona el sub-tab "Reportes"
- **THEN** se muestra:
  - Tarjetas métricas: Total alumnos, % aprobados, % desaprobados, Actividades totales
  - BarChart: Distribución de notas (rangos)
  - PieChart: Proporción aprobados/desaprobados

#### Scenario: Reportes sin datos
- **WHEN** no hay datos de calificaciones para la comisión
- **THEN** las tarjetas muestran "--" y los gráficos están vacíos con mensaje "No hay datos disponibles"

### Requirement: Resultados se recalculan al cambiar umbral
El sistema SHALL asegurar que los datos de análisis (atrasados, ranking, notas, reportes) reflejen el umbral actual. Cuando se guarda un nuevo umbral, el sistema SHALL invalidar la caché de TanStack Query para estos endpoints.

#### Scenario: Recalcular al cambiar umbral
- **WHEN** el profesor cambia el umbral y lo guarda
- **THEN** al volver al tab Resultados, los datos muestran el cálculo con el nuevo umbral (los queries se refetchean automáticamente)
