## ADDED Requirements

### Requirement: Profesor puede ver lista de comisiones asignadas
El sistema SHALL mostrar al profesor autenticado una lista de todas las comisiones (materias + cohortes) que tiene asignadas. Cada comisión SHALL mostrar nombre de materia, cohorte, cantidad de alumnos y un indicador de progreso. El sistema SHALL permitir navegar a la vista detalle de cada comisión haciendo clic en la fila o tarjeta.

#### Scenario: Lista vacía
- **WHEN** el profesor autenticado no tiene comisiones asignadas
- **THEN** se muestra un mensaje "No tenés comisiones asignadas" con un EmptyState

#### Scenario: Lista con comisiones
- **WHEN** el profesor tiene comisiones asignadas
- **THEN** se muestra una grilla de tarjetas (shadcn Card) con nombre de materia, cohorte, cantidad de alumnos y progreso

#### Scenario: Navegación a comisión
- **WHEN** el profesor hace clic en una comisión
- **THEN** el sistema navega a `/app/academico/{materiaId}` y carga la ComisionPage con tabs

#### Scenario: Error de carga
- **WHEN** la API de comisiones falla (timeout, 500)
- **THEN** se muestra un mensaje de error con botón "Reintentar"

### Requirement: Profesor puede filtrar comisiones por nombre
El sistema SHALL proveer un campo de búsqueda/text input que permita filtrar las comisiones por nombre de materia en tiempo real, sin recargar la página.

#### Scenario: Filtro por nombre
- **WHEN** el profesor escribe "Matemática" en el campo de búsqueda
- **THEN** solo se muestran las comisiones cuyo nombre contenga "Matemática" (case-insensitive)

#### Scenario: Filtro sin resultados
- **WHEN** el profesor escribe un texto que no coincide con ninguna comisión
- **THEN** se muestra "No se encontraron comisiones" con sugerencia de ajustar el filtro
