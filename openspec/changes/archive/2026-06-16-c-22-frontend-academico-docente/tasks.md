## 1. Foundation — Dependencies, Types & Service Layer

- [ ] 1.1 Install new dependencies: `react-dropzone`, `recharts`, `xlsx` (parseo de Excel en frontend)
- [ ] 1.2 Create `frontend/src/features/academico/types/index.ts` con tipos: `Comision`, `AlumnoAtrasado`, `RankingEntry`, `NotaFinal`, `Reporte`, `EntregaSinCorregir`, `Comunicacion`, `TrackingStatus`, `MonitoreoEstudiante`
- [ ] 1.3 Create `frontend/src/features/academico/services/academico-service.ts` con funciones para todos los endpoints (C-10, C-11, C-12), cada función tipada con los types del paso 1.2
- [ ] 1.4 Create barrel exports: `frontend/src/features/academico/hooks/index.ts` y `frontend/src/features/academico/components/index.ts`

## 2. Comision List — Listado de comisiones del profesor

- [ ] 2.1 Create `frontend/src/features/academico/hooks/use-comisiones.ts`: TanStack Query hook que fetchea la lista de comisiones del profesor, con estado de loading/error/data vacía
- [ ] 2.2 Create `frontend/src/features/academico/components/ComisionCard.tsx`: Componente de tarjeta (<200 LOC) que muestra nombre, cohorte, alumnos, progreso con shadcn Card
- [ ] 2.3 Create `frontend/src/features/academico/pages/ComisionListPage.tsx`: Página que renderiza la grilla de ComisionCard con filtro por nombre, EmptyState cuando no hay comisiones, manejo de error con reintento
- [ ] 2.4 Create `frontend/src/features/academico/pages/ComisionListPage.test.tsx`: Tests con Vitest + Testing Library — lista vacía, lista con datos, filtro, error de carga, navegación

## 3. Importación de Calificaciones

- [ ] 3.1 Create `frontend/src/features/academico/hooks/use-importar-calificaciones.ts`: TanStack Query mutations para importar (upload file) y confirmar, con manejo de placeholderData para desarrollo sin backend
- [ ] 3.2 Create `frontend/src/features/academico/components/ImportacionForm.tsx`: Componente (<200 LOC) con FileDropzone (react-dropzone) que valida tipo MIME, muestra preview de actividades en DataTable con checkboxes, botón de confirmar con estados de carga
- [ ] 3.3 Write tests para ImportacionForm y use-importar-calificaciones — upload válido, archivo inválido, confirmación con/sin selección, error de red

## 4. Umbral de Aprobación

- [ ] 4.1 Create `frontend/src/features/academico/hooks/use-umbral.ts`: TanStack Query query (GET) + mutation (PUT) para el umbral, con invalidación de queries de análisis al guardar
- [ ] 4.2 Create `frontend/src/features/academico/components/UmbralConfig.tsx`: Componente (<200 LOC) con shadcn Slider (0-100), display numérico, botón Guardar (deshabilitado si no hay cambios), estados de carga/error
- [ ] 4.3 Write tests para UmbralConfig — carga de umbral, cambio de valor, guardado exitoso, error de guardado, botón deshabilitado sin cambios

## 5. Análisis Académico — Atrasados, Ranking, Notas Finales y Reportes

- [ ] 5.1 Create hooks: `use-atrasados.ts`, `use-ranking.ts`, `use-notas-finales.ts`, `use-reportes.ts` — cada uno con TanStack Query query hacia su endpoint, staleTime 30s, refetchOnMount
- [ ] 5.2 Create `frontend/src/features/academico/components/TablaAtrasados.tsx`: DataTable con columnas Legajo, Nombre, % aprobación, Actividades faltantes; filas expandibles con detalle de actividades; estados vacío/error
- [ ] 5.3 Create `frontend/src/features/academico/components/TablaRanking.tsx`: DataTable con Posición, Legajo, Nombre, Actividades aprobadas, % del total; top 3 con highlight oro/plata/bronce
- [ ] 5.4 Create `frontend/src/features/academico/components/NotasFinales.tsx`: DataTable con Legajo, Nombre, Nota Final, Estado (Aprobado/Desaprobado) con badges de color
- [ ] 5.5 Create `frontend/src/features/academico/components/ReportesRapidos.tsx`: Tarjetas métricas (shadcn Card) + BarChart (distribución de notas) + PieChart (aprobados/desaprobados) con Recharts; estado vacío con "--"
- [ ] 5.6 Create `frontend/src/features/academico/components/ResultadosTabs.tsx`: Componente contenedor (<200 LOC) con sub-tabs (shadcn Tabs) que agrupa los 4 componentes anteriores
- [ ] 5.7 Write tests para TablaAtrasados, TablaRanking, NotasFinales y ReportesRapidos — datos cargados, vacío, error, expandir fila, highlight top 3

## 6. Entregas Sin Corregir

- [ ] 6.1 Create `frontend/src/features/academico/hooks/use-entregas-sin-corregir.ts`: Mutation para upload de reporte, query para listado y trigger de export (descarga de archivo)
- [ ] 6.2 Create `frontend/src/features/academico/components/EntregasSinCorregir.tsx`: Componente (<200 LOC) con FileDropzone para upload, DataTable con Alumno/Actividad/Fecha/Días/Estado, botón Exportar (deshabilitado sin datos)
- [ ] 6.3 Write tests para EntregasSinCorregir — upload de reporte, tabla con datos, vacío, export, error

## 7. Comunicación con Atrasados

- [ ] 7.1 Create `frontend/src/features/academico/hooks/use-comunicacion.ts`: Mutations para preview y envío, query para tracking con refetchInterval: 5000 y enabled condicional, timer de 2min max
- [ ] 7.2 Create `frontend/src/features/academico/components/ComunicacionAtrasados.tsx`: Componente (<250 LOC) con selector multiselect (checkbox table), contador "X seleccionados", preview en Card, botón Enviar, tracking con badges de estado, detención automática de polling
- [ ] 7.3 Write tests para ComunicacionAtrasados — selección múltiple, preview, envío exitoso, tracking con estados, timeout, historial

## 8. Monitoreo de Estudiantes

- [ ] 8.1 Create `frontend/src/features/academico/hooks/use-monitoreo.ts`: TanStack Query con refetchInterval: 30000 para auto-refresh
- [ ] 8.2 Create `frontend/src/features/academico/components/MonitoreoEstudiantes.tsx`: Componente (<200 LOC) con FilterBar (select de estado + search input client-side) y DataTable con badges de estado (Al día/Atrasado/Sin entregas), indicador de refresh
- [ ] 8.3 Write tests para MonitoreoEstudiantes — filtro por estado, búsqueda, combinación, sin resultados, auto-refresh

## 9. Pages, Routing & Tabs Container

- [ ] 9.1 Create `frontend/src/features/academico/pages/ComisionPage.tsx`: Página multi-tab (shadcn Tabs) con tabs: Importar, Umbral, Resultados (con sub-tabs), Entregas, Comunicación, Monitoreo; loading state inicial, manejo de materiaId no encontrado
- [ ] 9.2 Wire up routing en frontend: agregar rutas lazy-loaded `/app/academico` → ComisionListPage, `/app/academico/:materiaId` → ComisionPage, protegidas por AuthGuard + PermissionGuard
- [ ] 9.3 Create `frontend/src/features/academico/pages/ComisionPage.test.tsx`: Tests de integración — navegación entre tabs, carga de cada tab, cambio de umbral invalida resultados

## 10. Verificación Final

- [ ] 10.1 Verify all lint + TypeScript compilation: `npx tsc --noEmit` sin errores
- [ ] 10.2 Run test suite: `npx vitest run` con todos los tests pasando
- [ ] 10.3 Verify coverage: ≥80% líneas en el módulo academico
