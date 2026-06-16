## ADDED Requirements

### Requirement: Profesor puede ver umbral de aprobación actual
El sistema SHALL mostrar el porcentaje de umbral de aprobación configurado para la comisión. El valor SHALL obtenerse de `GET /api/v1/materias/{materiaId}/umbral` al cargar el tab. El sistema SHALL mostrar un slider visual (shadcn Slider) de 0 a 100 con el valor actual, y el valor numérico al lado.

#### Scenario: Cargar umbral existente
- **WHEN** el profesor abre el tab "Umbral" y la comisión ya tiene un umbral configurado
- **THEN** el slider muestra el valor actual (ej: 60) y el texto "Umbral de aprobación: 60%"

#### Scenario: Sin umbral configurado
- **WHEN** no hay umbral configurado para la comisión
- **THEN** el slider muestra valor por defecto 60% con texto "Umbral de aprobación: 60% (default)"

#### Scenario: Error al cargar umbral
- **WHEN** la API de umbral falla
- **THEN** se muestra mensaje de error "No se pudo cargar la configuración de umbral" con botón "Reintentar"

### Requirement: Profesor puede modificar el umbral de aprobación
El sistema SHALL permitir al profesor cambiar el umbral de aprobación moviendo el slider. Los cambios SHALL persistirse con `PUT /api/v1/materias/{materiaId}/umbral` cuando el profesor hace clic en "Guardar". Al guardar exitosamente, el sistema SHALL invalidar los queries de análisis (`["analisis", materiaId]`) para que los resultados se recalculen.

#### Scenario: Modificar umbral y guardar
- **WHEN** el profesor mueve el slider a 75% y hace clic en "Guardar"
- **THEN** el sistema envía PUT con el nuevo valor, muestra "Umbral guardado correctamente", y los tabs de Resultados se recargan automáticamente

#### Scenario: Guardar mismo valor
- **WHEN** el profesor hace clic en "Guardar" sin haber cambiado el valor
- **THEN** el botón está deshabilitado (no hay cambios para guardar)

#### Scenario: Error al guardar umbral
- **WHEN** la API de actualización falla
- **THEN** se muestra "Error al guardar el umbral" con el mensaje del servidor
