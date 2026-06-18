# finanzas-liquidaciones Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Vista de liquidaciones del período con segmentación

El sistema SHALL proporcionar una vista de liquidaciones del período actual que muestre el preview de cálculo con segmentación por tipo (General / NEXO / Excluido por factura) y KPIs agregados.

#### Scenario: Vista con datos
- **WHEN** el usuario FINANZAS navega a `/finanzas/liquidaciones` y selecciona cohorte + período
- **THEN** el sistema llama a GET `/api/v1/liquidaciones/preview?cohorte_id=:id&periodo=:periodo`
- **THEN** el sistema muestra la tabla de preview con columnas: usuario, rol, monto_base, monto_plus, total, es_nexo, excluido_por_factura
- **THEN** el sistema muestra KPIs: total_sin_factura, total_con_factura, cantidad_docentes, cantidad_nexos, cantidad_excluidos_por_factura
- **THEN** el sistema permite filtrar la tabla por segmento (General / NEXO / Factura)

#### Scenario: Vista sin datos
- **WHEN** no existen liquidaciones para el cohorte y período seleccionados
- **THEN** el sistema muestra un mensaje "No hay liquidaciones para este período"
- **THEN** el sistema oculta los KPIs

#### Scenario: Error de carga
- **WHEN** la llamada a la API falla (error de red o 5xx)
- **THEN** el sistema muestra un Alert de error con el mensaje del backend
- **THEN** el sistema ofrece un botón de reintento

### Requirement: Cierre de liquidación

El sistema SHALL permitir cerrar una liquidación individual, transicionando su estado de Abierta a Cerrada.

#### Scenario: Cierre exitoso
- **WHEN** el usuario hace clic en "Cerrar" sobre una liquidación en estado Abierta
- **WHEN** el usuario confirma en un diálogo de confirmación
- **THEN** el sistema llama a POST `/api/v1/liquidaciones/{id}/cerrar`
- **THEN** el sistema muestra un toast de éxito "Liquidación cerrada correctamente"
- **THEN** el sistema actualiza la tabla (invalida queries de liquidaciones)

#### Scenario: Cierre de liquidación ya cerrada
- **WHEN** el usuario intenta cerrar una liquidación ya en estado Cerrada
- **THEN** el sistema llama a POST `/api/v1/liquidaciones/{id}/cerrar`
- **THEN** el backend responde 409 Conflict
- **THEN** el sistema muestra un toast de error con el mensaje del backend

### Requirement: Historial de liquidaciones

El sistema SHALL proporcionar un listado paginado de liquidaciones con filtros por cohorte, período y estado.

#### Scenario: Listado con filtros
- **WHEN** el usuario navega a `/finanzas/liquidaciones/historial`
- **THEN** el sistema muestra filtros de cohorte (selector), período (input YYYY-MM), estado (Abierta/Cerrada)
- **THEN** el sistema llama a GET `/api/v1/liquidaciones/?cohorte_id=:id&periodo=:periodo&estado=:estado&limit=:n&offset=:m`
- **THEN** el sistema muestra una tabla con paginación

#### Scenario: Paginación
- **WHEN** el resultado tiene más de `limit` registros
- **THEN** el sistema muestra controles de paginación (anterior/siguiente)
- **THEN** al cambiar de página, el sistema actualiza el offset y vuelve a consultar

### Requirement: Detalle de liquidación

El sistema SHALL mostrar el detalle completo de una liquidación individual.

#### Scenario: Ver detalle
- **WHEN** el usuario hace clic en una liquidación de la tabla
- **THEN** el sistema navega a `/finanzas/liquidaciones/:id`
- **THEN** el sistema llama a GET `/api/v1/liquidaciones/{id}`
- **THEN** el sistema muestra: usuario, rol, monto_base, monto_plus, total, es_nexo, excluido_por_factura, estado, período, cohorte, comisiones_detalle
- **THEN** si está en estado Abierta, muestra botón "Cerrar liquidación"

