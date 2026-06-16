## 1. Foundation & Shared Infrastructure

- [ ] 1.1 Create `features/coordinacion/` directory structure with all 7 sub-feature folders
- [ ] 1.2 Create `shared/types/coordinacion.ts` with shared types: Equipo, Aviso, Tarea, Coloquio, Encuentro, Cohorte, Programa, FechaEvaluacion
- [ ] 1.3 Create `shared/components/ui/DataTable.tsx` wrapper around @tanstack/react-table with sorting, filtering, pagination, loading/empty/error states
- [ ] 1.4 Create `shared/components/ui/FilterBar.tsx` reusable filter bar component
- [ ] 1.5 Create `shared/components/ui/StatusBadge.tsx` for consistent status display
- [ ] 1.6 Create `shared/components/ui/EmptyState.tsx` for empty table states
- [ ] 1.7 Create `shared/components/ui/ConfirmDialog.tsx` for delete/cancel confirmations
- [ ] 1.8 Create `shared/components/ui/WizardSteps.tsx` reusable step indicator for wizard flows

## 2. Equipos Docentes — Services & Types

- [ ] 2.1 Create `features/coordinacion/equipos/types/index.ts` with DTOs: EquipoAsignacion, UsuarioDocente, AsignacionRequest, ClonarRequest, EquipoFilters
- [ ] 2.2 Create `features/coordinacion/equipos/services/equiposService.ts` with API calls: misEquipos, listUsuarios, asignar, asignarMasiva, clonar, actualizarVigencia, exportar
- [ ] 2.3 Create `features/coordinacion/equipos/hooks/useEquipos.ts` with TanStack Query hooks for equipos queries and mutations
- [ ] 2.4 Create `features/coordinacion/equipos/hooks/useUsuariosDocentes.ts` with hooks for admin user management
- [ ] 2.5 Create `features/coordinacion/equipos/hooks/useAsignaciones.ts` with hooks for assignment CRUD

## 3. Equipos Docentes — Components & Pages

- [ ] 3.1 Create `features/coordinacion/equipos/components/MisEquiposTable.tsx` table with filters (estado, materia, rol, carrera, cohorte)
- [ ] 3.2 Create `features/coordinacion/equipos/components/UsuariosTable.tsx` admin user management table with CRUD actions
- [ ] 3.3 Create `features/coordinacion/equipos/components/AsignacionesTable.tsx` assignments table with filters
- [ ] 3.4 Create `features/coordinacion/equipos/components/AsignarForm.tsx` individual assignment form
- [ ] 3.5 Create `features/coordinacion/equipos/components/AsignarMasivaForm.tsx` bulk assignment form with multi-select
- [ ] 3.6 Create `features/coordinacion/equipos/components/ClonarForm.tsx` clone team form with origen→destino selectors
- [ ] 3.7 Create `features/coordinacion/equipos/components/VigenciaForm.tsx` bulk date update form
- [ ] 3.8 Create `features/coordinacion/equipos/pages/EquiposDashboardPage.tsx` tabbed main page (Mis Equipos | Admin Usuarios | Asignaciones)
- [ ] 3.9 Create `features/coordinacion/equipos/pages/AsignarPage.tsx` with AsignarForm + AsignarMasivaForm tabs
- [ ] 3.10 Create `features/coordinacion/equipos/pages/ClonarPage.tsx` with ClonarForm

## 4. Avisos del Sistema — Services & Types

- [ ] 4.1 Create `features/coordinacion/avisos/types/index.ts` with DTOs: Aviso, AvisoFormData, AvisoFilters, AlcanceAviso, Severidad
- [ ] 4.2 Create `features/coordinacion/avisos/services/avisosService.ts` with API calls: list, create, update, delete, acknowledge
- [ ] 4.3 Create `features/coordinacion/avisos/hooks/useAvisos.ts` with TanStack Query hooks for avisos CRUD

## 5. Avisos del Sistema — Components & Pages

- [ ] 5.1 Create `features/coordinacion/avisos/components/AvisosTable.tsx` with filters (título, severidad, estado, alcance, fechas)
- [ ] 5.2 Create `features/coordinacion/avisos/components/AvisoForm.tsx` form with campos: título, cuerpo (textarea/simple), alcance (select: global/materia/cohorte), selector materia/cohorte condicional, severidad select, roles destinatarios multi-select, fechas vigencia, orden numero, require_ack checkbox, toggle activo/inactivo
- [ ] 5.3 Create `features/coordinacion/avisos/components/AvisoDetailDrawer.tsx` side panel/drawer with full aviso detail + ack status
- [ ] 5.4 Create `features/coordinacion/avisos/pages/AvisosListPage.tsx` with AvisosTable + drawer
- [ ] 5.5 Create `features/coordinacion/avisos/pages/AvisoFormPage.tsx` for create/edit with AvisoForm

## 6. Tareas Internas — Services & Types

- [ ] 6.1 Create `features/coordinacion/tareas/types/index.ts` with DTOs: Tarea, Comentario, TareaFormData, TareaFilters, EstadoTarea
- [ ] 6.2 Create `features/coordinacion/tareas/services/tareasService.ts` with API calls: misTareas, listAll, create, updateEstado, addComentario, delegar
- [ ] 6.3 Create `features/coordinacion/tareas/hooks/useTareas.ts` with TanStack Query hooks for tareas queries and mutations

## 7. Tareas Internas — Components & Pages

- [ ] 7.1 Create `features/coordinacion/tareas/components/MisTareasTable.tsx` with filters (estado, materia, asignador)
- [ ] 7.2 Create `features/coordinacion/tareas/components/TareasAdminTable.tsx` admin view with advanced filters
- [ ] 7.3 Create `features/coordinacion/tareas/components/TareaForm.tsx` create/edit form with título, descripción, docente asignado, materia, criterio de cierre
- [ ] 7.4 Create `features/coordinacion/tareas/components/TareaDetailModal.tsx` modal with details, comment thread, estado changer, delegate button
- [ ] 7.5 Create `features/coordinacion/tareas/components/ComentarioThread.tsx` inline comment thread component
- [ ] 7.6 Create `features/coordinacion/tareas/pages/MisTareasPage.tsx` with MisTareasTable
- [ ] 7.7 Create `features/coordinacion/tareas/pages/TareasAdminPage.tsx` with TareasAdminTable + create button
- [ ] 7.8 Create `features/coordinacion/tareas/pages/CrearTareaPage.tsx` with TareaForm

## 8. Monitores Transversales — Services, Components & Pages

- [ ] 8.1 Create `features/coordinacion/monitores/types/index.ts` with DTOs: AlumnoEstado, MonitorFilters
- [ ] 8.2 Create `features/coordinacion/monitores/services/monitoresService.ts` with API calls: listAlumnos, exportar
- [ ] 8.3 Create `features/coordinacion/monitores/hooks/useMonitores.ts` with TanStack Query hooks
- [ ] 8.4 Create `features/coordinacion/monitores/components/MonitorTable.tsx` with filters (materia, regional, comisión, búsqueda, estado, rango fechas)
- [ ] 8.5 Create `features/coordinacion/monitores/pages/MonitorGeneralPage.tsx` with MonitorTable + export button + limpiar filtros

## 9. Encuentros Admin — Services, Components & Pages

- [ ] 9.1 Create `features/coordinacion/encuentros/types/index.ts` with DTOs: Encuentro, EncuentroFilters
- [ ] 9.2 Create `features/coordinacion/encuentros/services/encuentrosService.ts` with API calls: listAdmin
- [ ] 9.3 Create `features/coordinacion/encuentros/hooks/useEncuentros.ts` with TanStack Query hooks
- [ ] 9.4 Create `features/coordinacion/encuentros/components/EncuentrosTable.tsx` with filters (materia, docente, rango fechas, estado)
- [ ] 9.5 Create `features/coordinacion/encuentros/components/EncuentroDetailPanel.tsx` detail panel
- [ ] 9.6 Create `features/coordinacion/encuentros/pages/EncuentrosAdminPage.tsx` with EncuentrosTable

## 10. Coloquios — Services & Types

- [ ] 10.1 Create `features/coordinacion/coloquios/types/index.ts` with DTOs: Convocatoria, MetricasColoquios, ColoquioFormData, Reserva
- [ ] 10.2 Create `features/coordinacion/coloquios/services/coloquiosService.ts` with API calls: metricas, list, create, update, delete, importarAlumnos, agenda
- [ ] 10.3 Create `features/coordinacion/coloquios/hooks/useColoquios.ts` with TanStack Query hooks

## 11. Coloquios — Components & Pages

- [ ] 11.1 Create `features/coordinacion/coloquios/components/MetricasCards.tsx` KPI cards (total alumnos, instancias activas, reservas, notas)
- [ ] 11.2 Create `features/coordinacion/coloquios/components/MetricasCharts.tsx` Recharts integration (pie chart distribution, bar chart)
- [ ] 11.3 Create `features/coordinacion/coloquios/components/ConvocatoriasTable.tsx` with metrics columns
- [ ] 11.4 Create `features/coordinacion/coloquios/components/ConvocatoriaForm.tsx` create/edit form with días/cupos
- [ ] 11.5 Create `features/coordinacion/coloquios/components/ImportarAlumnosForm.tsx` file upload form
- [ ] 11.6 Create `features/coordinacion/coloquios/pages/ColoquiosDashboardPage.tsx` tabbed: Métricas + Convocatorias

## 12. Setup Cuatrimestre — Wizard Components & Pages

- [ ] 12.1 Create `features/coordinacion/setup-cuatrimestre/types/index.ts` with DTOs: SetupState, SetupStep
- [ ] 12.2 Create `features/coordinacion/setup-cuatrimestre/services/setupService.ts` delegating to existing API services
- [ ] 12.3 Create `features/coordinacion/setup-cuatrimestre/components/SetupWizard.tsx` orchestrator with step state management (useReducer)
- [ ] 12.4 Create `features/coordinacion/setup-cuatrimestre/components/StepCrearCohorte.tsx` paso 1: cohort form
- [ ] 12.5 Create `features/coordinacion/setup-cuatrimestre/components/StepClonarEquipo.tsx` paso 2: origen→destino selectors
- [ ] 12.6 Create `features/coordinacion/setup-cuatrimestre/components/StepAjustarAsignaciones.tsx` paso 3: editable assignments table
- [ ] 12.7 Create `features/coordinacion/setup-cuatrimestre/components/StepSubirProgramas.tsx` paso 4: file upload per materia
- [ ] 12.8 Create `features/coordinacion/setup-cuatrimestre/components/StepFechasEvaluacion.tsx` paso 5: evaluation dates table
- [ ] 12.9 Create `features/coordinacion/setup-cuatrimestre/components/StepPublicarAviso.tsx` paso 6: welcome aviso pre-filled
- [ ] 12.10 Create `features/coordinacion/setup-cuatrimestre/pages/SetupPage.tsx` with SetupWizard

## 13. Pages & Routing Integration

- [ ] 13.1 Update `App.tsx` with new lazy-loaded routes for each sub-feature under PermissionRoute guards
- [ ] 13.2 Create sidebar navigation entries for coordinacion features in layout
- [ ] 13.3 Verify all imports resolve correctly and run `npm run build` (no failures)

## 14. Tests — Equipos Docentes

- [ ] 14.1 Write tests for MisEquiposTable: renders table, filters work, error state, empty state
- [ ] 14.2 Write tests for AsignarForm: validation, submit success, error handling
- [ ] 14.3 Write tests for ClonarForm: validation, submit success, error on existing assignments
- [ ] 14.4 Write tests for equiposService: all API calls with MSW handlers

## 15. Tests — Avisos

- [ ] 15.1 Write tests for AvisosTable: renders with data, filters, toggle publish
- [ ] 15.2 Write tests for AvisoForm: create/edit, validation, alcance condicional
- [ ] 15.3 Write tests for avisosService: CRUD + ack with MSW handlers

## 16. Tests — Tareas Internas

- [ ] 16.1 Write tests for TareaForm: create, validation, assignment
- [ ] 16.2 Write tests for TareaDetailModal: estado change, comments thread, delegation
- [ ] 16.3 Write tests for MisTareasTable: filters, empty state, error
- [ ] 16.4 Write tests for tareasService: all workflows with MSW handlers

## 17. Tests — Monitores, Encuentros, Coloquios

- [ ] 17.1 Write tests for MonitorTable: filters, limpiar filtros, export button
- [ ] 17.2 Write tests for EncuentrosTable: renders, filters, detail panel
- [ ] 17.3 Write tests for ConvocatoriaForm: create/edit, validation, import alumnos
- [ ] 17.4 Write tests for MetricasCards: loading, data, error states
- [ ] 17.5 Write tests for coloquiosService: metricas, convocatorias, import with MSW handlers

## 18. Tests — Setup Cuatrimestre & Routing

- [ ] 18.1 Write tests for SetupWizard: navigation between steps, back/next, cancel
- [ ] 18.2 Write tests for StepCrearCohorte: form validation, submit
- [ ] 18.3 Write tests for routing: PermissionRoute guards for each new route
