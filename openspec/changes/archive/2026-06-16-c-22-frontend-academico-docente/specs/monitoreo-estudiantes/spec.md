## ADDED Requirements

### Requirement: Tutor/Profesor puede ver monitoreo de estudiantes
El sistema SHALL mostrar una tabla filtrable con el estado de actividad de los estudiantes de una comisión. La tabla SHALL incluir columnas: Legajo, Nombre, Actividades entregadas, Actividades corregidas, Última entrega, Estado general (Al día / Atrasado / Sin entregas). Los datos SHALL obtenerse de un endpoint de monitoreo (según diseño del backend).

#### Scenario: Monitoreo cargado
- **WHEN** el tutor/profesor abre el tab "Monitoreo"
- **THEN** se muestra una DataTable con todos los estudiantes de la comisión y sus indicadores de actividad

#### Scenario: Monitoreo con estados visuales
- **WHEN** un estudiante tiene todas las actividades entregadas y corregidas
- **THEN** el estado muestra "Al día" en badge verde
- **WHEN** un estudiante tiene entregas sin corregir
- **THEN** el estado muestra "Atrasado" en badge amarillo
- **WHEN** un estudiante no tiene entregas registradas
- **THEN** el estado muestra "Sin entregas" en badge gris

### Requirement: Tutor/Profesor puede filtrar monitoreo
El sistema SHALL proveer filtros para la tabla de monitoreo: filtro por estado (select: Todos / Al día / Atrasado / Sin entregas) y búsqueda por texto (legajo o nombre). Los filtros SHALL aplicar en el cliente (client-side filtering sobre los datos cacheados).

#### Scenario: Filtro por estado
- **WHEN** el tutor selecciona "Atrasado" en el filtro de estado
- **THEN** la tabla muestra solo los estudiantes con estado "Atrasado"

#### Scenario: Búsqueda por nombre
- **WHEN** el tutor escribe "García" en el campo de búsqueda
- **THEN** la tabla se filtra mostrando solo estudiantes cuyo nombre contenga "García"

#### Scenario: Combinación de filtros
- **WHEN** el tutor selecciona estado "Atrasado" Y busca "García"
- **THEN** la tabla muestra solo los estudiantes atrasados con nombre "García"

#### Scenario: Filtro sin resultados
- **WHEN** ningún estudiante coincide con los filtros aplicados
- **THEN** se muestra "No se encontraron estudiantes con los filtros seleccionados"

### Requirement: Monitoreo se actualiza periódicamente
El sistema SHALL refrescar los datos de monitoreo automáticamente cada 30 segundos usando `refetchInterval` de TanStack Query, para reflejar cambios recientes (nuevas entregas, correcciones).

#### Scenario: Auto-refresh de monitoreo
- **WHEN** el tutor está en el tab "Monitoreo" y pasan 30 segundos
- **THEN** los datos se refetchean automáticamente sin interrumpir la interacción del usuario

#### Scenario: Indicador de refresh
- **WHEN** los datos se están actualizando
- **THEN** se muestra un indicador sutil (spinner pequeño o texto "Actualizando...") sin interrumpir la vista
