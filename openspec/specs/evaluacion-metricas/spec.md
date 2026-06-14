## ADDED Requirements

### Requirement: Panel de métricas consolidadas

El sistema SHALL exponer un endpoint que consolide las métricas principales del módulo de coloquios para el tenant actual. Las métricas SHALL ser: `total_alumnos` (cantidad de alumnos en PadronColoquio sin soft-delete), `instancias_activas` (cantidad de Evaluaciones activas), `reservas_activas` (cantidad de ReservaEvaluacion con estado Activa), `notas_registradas` (cantidad de ResultadoEvaluacion registrados).

#### Scenario: Métricas con datos existentes
- **WHEN** un COORDINADOR consulta GET /api/coloquios/metricas
- **THEN** el sistema retorna {total_alumnos: N, instancias_activas: M, reservas_activas: P, notas_registradas: Q} donde N, M, P, Q son los conteos reales del tenant

#### Scenario: Métricas sin datos
- **WHEN** un COORDINADOR consulta métricas en un tenant sin actividad de coloquios
- **THEN** el sistema retorna {total_alumnos: 0, instancias_activas: 0, reservas_activas: 0, notas_registradas: 0}

### Requirement: Acceso a métricas

El endpoint de métricas SHALL ser accesible para usuarios con rol COORDINADOR o ADMIN.

#### Scenario: Acceso denegado a ALUMNO
- **WHEN** un ALUMNO intenta consultar métricas
- **THEN** el sistema rechaza la operación con error 403
