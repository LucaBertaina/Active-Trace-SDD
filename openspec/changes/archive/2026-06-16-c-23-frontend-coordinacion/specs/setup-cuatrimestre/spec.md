## ADDED Requirements

### Requirement: COORDINADOR ejecuta setup de cuatrimestre
El sistema SHALL guiar al COORDINADOR a través de un flujo multi-paso para preparar el nuevo período académico (FL-03).

#### Scenario: Paso 1 — Crear cohorte
- **WHEN** el COORDINADOR inicia el setup
- **THEN** el sistema muestra el paso 1: formulario para crear la nueva cohorte (identificador, nombre, fechas de vigencia)
- **AND** al completar, envía POST a `/api/v1/estructura/cohortes`

#### Scenario: Paso 2 — Clonar equipo
- **WHEN** el COORDINADOR completa el paso 1
- **THEN** el sistema muestra el paso 2: selector de equipo origen (materia × carrera × cohorte anterior) y destino (cohorte nueva)
- **AND** al confirmar, envía POST a `/api/v1/equipos/clonar`

#### Scenario: Paso 3 — Ajustar asignaciones
- **WHEN** el COORDINADOR completa el paso 2
- **THEN** el sistema muestra el paso 3: tabla de asignaciones clonadas con opciones de editar, agregar, eliminar

#### Scenario: Paso 4 — Subir programas
- **WHEN** el COORDINADOR completa el paso 3
- **THEN** el sistema muestra el paso 4: file upload para subir programas de materia
- **AND** permite asociar cada programa a una materia × carrera × cohorte
- **AND** envía POST a `/api/v1/estructura/programas` por cada programa

#### Scenario: Paso 5 — Fechas de evaluación
- **WHEN** el COORDINADOR completa el paso 4
- **THEN** el sistema muestra el paso 5: tabla editable para registrar fechas de parciales, TP y coloquios
- **AND** al guardar, envía POST a `/api/v1/estructura/evaluaciones`

#### Scenario: Paso 6 — Publicar aviso de bienvenida
- **WHEN** el COORDINADOR completa el paso 5
- **THEN** el sistema muestra el paso 6: formulario para crear aviso de bienvenida
- **AND** pre-carga alcance = nueva cohorte, roles destinatarios = todos
- **AND** al publicar, envía POST a `/api/v1/avisos`

#### Scenario: Navegación entre pasos
- **WHEN** el COORDINADOR está en cualquier paso
- **THEN** puede navegar a los pasos anteriores (back) y posteriores (next) preservando los datos ya guardados
- **AND** el progreso se muestra visualmente con indicador de pasos

#### Scenario: Cancelar setup
- **WHEN** el COORDINADOR cancela el setup en cualquier paso
- **THEN** el sistema muestra confirmación "¿Está seguro de cancelar el setup? Los datos guardados permanecerán"
- **AND** redirige al dashboard de coordinación
