## Context

El SPA de trace ya tiene el shell funcional desde C-21: Vite + React 18 + TypeScript + Tailwind + shadcn/ui + React Router + TanStack Query. El layout (`AppLayout` con `Sidebar` y `Header`), auth (`AuthContext`, `AuthGuard`), permisos (`PermissionGuard`) y los servicios base (`api.ts` con interceptor Axios + refresh de JWT) están operativos. El directorio `frontend/src/features/academico/` ya está scaffolded (vacíos `components/` y `pages/`).

Los backends de C-10 (calificaciones y umbral), C-11 (análisis y reportes) y C-12 (comunicaciones) están listos. Este change conecta el frontend con esos endpoints para darle al perfil PROFESOR su flujo principal (FL-02).

**Stakeholders**: Profesores (uso diario), Tutores (monitoreo), Coordinadores (supervisión).

## Goals / Non-Goals

**Goals:**
- Implementar las 7 capabilities del proposal para el perfil PROFESOR
- Seguir la arquitectura feature-based existente (mismo patrón que `features/auth/`)
- Cada componente <200 LOC, cada hook manejando un query/mutation de TanStack Query
- Tests con Vitest + Testing Library para pages y componentes clave
- Cobertura ≥80% líneas, ≥90% reglas de negocio

**Non-Goals:**
- No implementar el backend (C-10, C-11, C-12 ya están)
- No modificar el shell existente (C-21 no se toca)
- No implementar responsive mobile (sigue siendo desktop-first)
- No implementar WebSockets (se usa polling)
- No implementar la vista de ALUMNO ni de COORDINADOR (futuros changes)

## Decisions

### D1: Single multi-tab page (ComisionPage) vs separate pages
**Decisión**: Single multi-tab page con tabs: Importar → Umbral → Resultados → Entregas → Comunicación → Monitoreo

**Rationale**: FL-02 es un flujo lineal. El profesor trabaja sobre UNA comisión a la vez. Tener tabs permite mantener el contexto (datos cacheados por TanStack Query) sin cambiar de ruta. Además, la data de Resultados se recalcula automáticamente cuando cambia el umbral.

**Alternativa considerada**: Páginas separadas para cada paso — más simple de testear pero peor UX porque el profesor pierde contexto.

### D2: File upload con react-dropzone
**Decisión**: Usar `react-dropzone` para el componente de upload de archivos

**Rationale**: shadcn/ui no tiene un componente de file upload nativo con drag-and-drop. `react-dropzone` es la librería estándar de React para esto: maneja drag-and-drop, validación de tipo/tamaño, progreso de upload. Se integra bien con el diseño Tailwind/shadcn.

**Alternativa considerada**: Input file nativo con estilos CSS — más simple pero sin drag-and-drop ni preview visual.

### D3: Polling con TanStack Query refetchInterval
**Decisión**: Usar `refetchInterval: 5000` de TanStack Query para tracking de comunicaciones

**Rationale**: WebSockets requerirían infraestructura adicional (Socket.IO en backend, contexto de conexión). El endpoint de tracking es liviano (GET simple). Polling cada 5s es más que suficiente para un estado que cambia en segundos/minutos. TanStack Query lo maneja impecable con `refetchInterval` y `enabled` condicional.

**Alternativa considerada**: Server-Sent Events (SSE) — más eficiente que polling pero requiere cambios en backend que no están en el scope.

### D4: Tablas con shadcn/ui DataTable (TanStack Table)
**Decisión**: Usar `shadcn/ui DataTable` que envuelve `@tanstack/react-table`

**Rationale**: Es el componente de tabla que ya viene con el ecosistema shadcn/ui. Proporciona sorting, filtering, paginación out-of-the-box. La experiencia visual es consistente con el resto del SPA. Ya debería estar disponible como componente en C-21.

**Alternativa considerada**: Tablas custom con HTML/Tailwind — más trabajo, menos features.

### D5: Gráficos con Recharts
**Decisión**: Usar `recharts` para gráficos en ReportesRápidos

**Rationale**: Recharts es React-native (componentes declarativos), liviano, y se integra naturalmente con el stack React. Soporta barChart, pieChart, lineChart que cubren las necesidades de reportes rápidos. No requiere configuración adicional.

**Alternativa considerada**: Chart.js + react-chartjs-2 — más pesado, menos React-idiomático.

### D6: State por comisión en TanStack Query cache
**Decisión**: Toda la data de una comisión se cachea con query keys `["comision", materiaId]`, `["analisis", materiaId]`, etc.

**Rationale**: No necesitamos global state (Redux/Zustand). Cada página puede fetch su data independientemente. TanStack Query maneja cache invalidation, refetch, stale-while-revalidate. Cuando el profesor cambia de comisión, los queries se recalculan automáticamente. Cuando cambia el umbral, invalidamos `["analisis", materiaId]` para forzar recálculo.

### D7: Permisos con PermissionGuard por ruta
**Decisión**: Las rutas de académico usan `PermissionGuard` con permisos específicos del módulo academico

**Rationale**: El RBAC de trace usa permisos `modulo:accion`. Para academico, los permisos serían `academico:ver`, `academico:importar`, `academico:comunicar`, etc. El `PermissionGuard` ya existente de C-21 valida estos permisos.

### D8: Respuestas del backend mockeadas para desarrollo temprano
**Decisión**: Los hooks de TanStack Query tendrán soporte para `placeholderData` mientras los backends no estén deployados en el entorno de desarrollo

**Rationale**: C-10, C-11, C-12 son changes del backend que pueden no estar deployados aún. Con `placeholderData` podemos desarrollar el frontend con data mockeada sin depender del backend real, y swapear a real cuando esté disponible.

## Routing Structure

```
/                               → AuthGuard redirects to /app
/app                            → AppLayout (sidebar + header)
/app/academico                  → AcademicoLayout (extends AppLayout)
  /app/academico                → ComisionListPage (lista de comisiones del profesor)
  /app/academico/:materiaId     → ComisionPage (multi-tab: importar, umbral, resultados, entregas, comunicación, monitoreo)
```

Las rutas se definen dentro del feature module con lazy loading via `React.lazy()`.

## Component Tree

```
App
└── AppLayout
    └── AcademicoLayout (agrega back button, título dinámico)
        ├── ComisionListPage
        │   └── ComisionCard[] (shadcn Card con nombre, cohorte, progreso)
        │
        └── ComisionPage
            ├── Tabs (shadcn Tabs)
            │   ├── Tab: Importar
            │   │   └── ImportacionForm
            │   │       ├── FileDropzone (react-dropzone)
            │   │       ├── ActivityPreviewTable (DataTable)
            │   │       └── ConfirmImportButton
            │   │
            │   ├── Tab: Umbral
            │   │   └── UmbralConfig
            │   │       ├── ThresholdSlider (shadcn Slider)
            │   │       └── SaveButton
            │   │
            │   ├── Tab: Resultados
            │   │   └── ResultadosTabs (sub-tabs internas)
            │   │       ├── TablaAtrasados (DataTable + expandable rows)
            │   │       ├── TablaRanking (DataTable sorted)
            │   │       ├── NotasFinales (DataTable grouped)
            │   │       └── ReportesRapidos
            │   │           ├── MetricCard (shadcn Card)
            │   │           ├── BarChart (Recharts)
            │   │           └── PieChart (Recharts)
            │   │
            │   ├── Tab: Entregas
            │   │   └── EntregasSinCorregir
            │   │       ├── FileDropzone (react-dropzone)
            │   │       ├── EntregasTable (DataTable)
            │   │       └── ExportButton
            │   │
            │   ├── Tab: Comunicación
            │   │   └── ComunicacionAtrasados
            │   │       ├── StudentSelector (Checkbox multiselect)
            │   │       ├── MessagePreview (Card)
            │   │       ├── SendButton
            │   │       └── TrackingStatus (badges + progress)
            │   │
            │   └── Tab: Monitoreo
            │       └── MonitoreoEstudiantes
            │           ├── FilterBar (select de estado, search input)
            │           └── MonitoreoTable (DataTable + status badges)
```

## Data Flow

```
ComisionListPage
  GET /api/v1/materias (o endpoint de comisiones del profesor)
  → useComisiones hook → TanStack Query → AcademicoService → api.ts → backend

ComisionPage — por materiaId:
  Importar:
    POST /api/v1/materias/{materiaId}/calificaciones/importar → preview
    POST /api/v1/materias/{materiaId}/calificaciones/confirmar → resultado

  Umbral:
    GET  /api/v1/materias/{materiaId}/umbral → valor actual
    PUT  /api/v1/materias/{materiaId}/umbral → update
    → onChange: invalidateQueries(["analisis", materiaId])

  Resultados (dependen del umbral):
    GET /api/v1/materias/{materiaId}/atrasados
    GET /api/v1/materias/{materiaId}/ranking
    GET /api/v1/materias/{materiaId}/notas-finales
    GET /api/v1/materias/{materiaId}/reportes

  Entregas:
    POST /api/v1/materias/{materiaId}/entregas-sin-corregir/importar → tabla
    GET  /api/v1/materias/{materiaId}/entregas-sin-corregir → list
    GET  /api/v1/materias/{materiaId}/entregas-sin-corregir/export → download

  Comunicación:
    POST /api/v1/comunicaciones/preview → message preview
    POST /api/v1/comunicaciones/enviar → send to queue
    GET  /api/v1/comunicaciones/{id}/tracking → status (polling 5s)

  Monitoreo:
    GET /api/v1/materias/{materiaId}/monitoreo?estado=X&search=Y
```

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **R1**: Los endpoints de C-10/C-11/C-12 no están disponibles durante el desarrollo frontend | Usar `placeholderData` en TanStack Query con data mock para desarrollo; swapear a queries reales cuando los backends estén deployados |
| **R2**: La importación de xlsx/csv puede tener archivos corruptos o formatos no soportados | `react-dropzone` valida tipo MIME y extensión. El backend valida el contenido. Mostrar errores claros al usuario |
| **R3**: Polling cada 5s puede generar carga innecesaria si hay muchos profesores abriendo tracking simultáneamente | El tracking solo se activa cuando el usuario está en el tab de Comunicación Y hay envíos pendientes (`enabled` condicional en TanStack Query). Máximo 2 minutos de polling, luego se detiene |
| **R4**: Umbral cambiante invalida toda la data de resultados, causando múltiples fetches simultáneos | Usar `staleTime` generoso (30s) en los queries de resultados. Solo invalidar queries activos con `refetchType: 'active'` |
| **R5**: Componentes grandes (>200 LOC) son difíciles de mantener | Dividir ComisionPage en subcomponentes. Cada tab es un componente independiente. Los hooks extraen toda la lógica de datos |
