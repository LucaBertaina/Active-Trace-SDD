## Context

El frontend de activia-trace tiene un SPA shell funcional desde C-21 (Vite + React 18 + TS + Tailwind v3 + shadcn/ui + React Router + TanStack Query + Vitest) y las features académicas/docente desde C-22 (`features/academico/`). El backend expone APIs REST para todos los módulos de coordinación (C-08 equipos, C-13 encuentros, C-14 coloquios, C-15 avisos, C-16 tareas, C-17 programas). No existen aún las vistas frontend que consume un COORDINADOR o ADMIN para gestionar el tenant.

Este change implementa 7 sub-features de coordinación en un nuevo feature module `features/coordinacion/`.

## Goals / Non-Goals

**Goals:**
- Implementar las 7 sub-features de coordinación como módulos independientes bajo `features/coordinacion/`
- Reutilizar el stack existente: TanStack Query, React Hook Form + Zod, shadcn/ui, Recharts
- Consumir exclusivamente endpoints existentes — sin cambios en backend
- Mantener lazy-loading de páginas para code-splitting
- Tipado fuerte: sin `any`, schemas Zod para formularios, interfaces para DTOs de API
- Tests unitarios + de integración con MSW y Testing Library

**Non-Goals:**
- No se toca el backend ni se agregan nuevos endpoints
- No se modifica la estructura de C-21 (auth, guards, layout, API client)
- No se implementan las features de FINANZAS (C-24) ni ADMIN estructural (C-24)
- No se implementa el portal del alumno ni features de Épica 1/2 (ya existen en C-22)
- No se agregan nuevas dependencias npm — todo lo necesario ya está instalado

## Decisions

### D-01: Feature module structure

Cada sub-feature vive en `features/coordinacion/{nombre}/` con la misma estructura:

```
features/coordinacion/{nombre}/
├── pages/              # Páginas (lazy-loaded)
│   ├── ListPage.tsx
│   └── DetailPage.tsx
├── components/         # Componentes específicos
├── hooks/              # Hooks con TanStack Query
├── services/           # Llamadas a API (get/post/patch/del)
└── types/              # Interfaces de dominio
```

**Rationale**: Consistencia con `features/academico/` de C-22. Cada sub-feature es autocontenida, facilitando el code-splitting y tests.

### D-02: Routing con lazy loading + PermissionRoute

Todas las rutas nuevas se agregan en `App.tsx` con:

```tsx
const EquiposListPage = lazy(() => import('@/features/coordinacion/equipos/pages/EquiposListPage'))
// ...

<Route element={<PermissionRoute permission="equipos:*" />}>
  <Route path="/coordinacion/equipos" element={<EquiposListPage />} />
  <Route path="/coordinacion/equipos/asignar" element={<AsignarPage />} />
  <Route path="/coordinacion/equipos/clonar" element={<ClonarPage />} />
  // ...
</Route>
```

**Rationale**: Lazy loading = menor bundle inicial. PermissionRoute se reutiliza del C-21. Los permisos siguen el formato `modulo:accion` (`equipos:asignar`, `avisos:publicar`, `tareas:asignar`, `coloquios:gestionar`, `encuentros:ver`, `monitores:ver`).

Estructura de rutas:
- `/coordinacion/equipos/*` — todos los features de equipos
- `/coordinacion/avisos/*` — ABM de avisos
- `/coordinacion/tareas/*` — tareas internas
- `/coordinacion/monitores/*` — monitores transversales
- `/coordinacion/encuentros/*` — encuentros admin
- `/coordinacion/coloquios/*` — gestión de coloquios
- `/coordinacion/setup/*` — wizard multi-paso

### D-03: DataTable genérica con TanStack Table

Se crea un componente `DataTable` reutilizable en `shared/components/ui/` que envuelve `@tanstack/react-table` con:
- Sorting, filtering, paginación server-side
- Columnas configurables vía props
- Estados loading / empty / error
- Checkbox para selección múltiple

**Rationale**: 6 de las 7 sub-features usan tablas. Centralizar evita duplicación. `@tanstack/react-table` ya está instalado.

### D-04: Formularios con React Hook Form + Zod

Cada ABM usa el patrón:
1. Schema Zod en `types/` (ej. `avisoSchema`)
2. Hook `useForm` con `zodResolver`
3. Componentes shadcn/ui (Input, Select, Checkbox, DatePicker si se agrega)

Los DatePicker se implementan con Popover + calendar de Radix (ya instalado) o input nativo `type="date"` para simplicidad.

**Rationale**: Consistente con C-22. `@hookform/resolvers` y Zod ya están instalados.

### D-05: Server state con TanStack Query

Cada sub-feature expone hooks que encapsulan queries y mutations:

```ts
// hooks/useEquipos.ts
export function useEquipos(filters: EquipoFilters) {
  return useQuery({
    queryKey: ['equipos', filters],
    queryFn: () => equiposService.list(filters),
  })
}

export function useAsignarDocente() {
  return useMutation({
    mutationFn: (data: AsignacionData) => equiposService.asignar(data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['equipos'] }),
  })
}
```

**Rationale**: Patrón estándar del proyecto. Invalidación automática tras mutations. Sin estado duplicado — todo viaja por TanStack Query.

### D-06: Wizard multi-paso para Setup Cuatrimestre

El setup (FL-03) se implementa como un wizard con 6 pasos:

```
┌─ Paso 1: Crear cohorte ────┐
│ form: nombre, fechas        │
├─ Paso 2: Clonar equipo ─────┤
│ select: origen → destino    │
├─ Paso 3: Ajustar asignaciones┤
│ tabla editable + masiva     │
├─ Paso 4: Subir programas ───┤
│ file upload + asignación    │
├─ Paso 5: Fechas evaluación ─┤
│ tabla editable + calendar   │
├─ Paso 6: Publicar aviso ────┤
│ form: título, cuerpo, scope │
└─────────────────────────────┘
```

Cada paso tiene su propio schema Zod. Estado global del wizard con `useReducer` o React Context. Progreso visual con indicador de pasos.

**Rationale**: Aislar la complejidad del setup multi-paso de las otras features. El wizard es una pieza orquestadora que llama a múltiples endpoints.

### D-07: Coloquios dashboard con Recharts

El panel de métricas (F7.1) usa Recharts (ya instalado) con:
- Cards de KPIs (Total alumnos, instancias activas, reservas, notas)
- Gráfico de torta para distribución de estados
- Bar chart para reservas por día

**Rationale**: Recharts es la librería de gráficos instalada en el proyecto desde C-22. No requiere nueva dependencia.

### D-08: Filtros persistentes en URL

Los filtros de búsqueda en tablas se mantienen en query params de la URL (`?materia=X&estado=Y`). Los hooks de TanStack Query leen los filtros desde `useSearchParams`.

**Rationale**: Permite compartir URLs con filtros aplicados, navegación con historial, y recarga manteniendo estado. Sin estado global extra.

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| **R-01**: C-23 tiene 7 sub-features → puede ser demasiado para una sola sesión de implementación si se hace secuencial | Las tasks están diseñadas para ser implementables en paralelo (cada sub-feature es independiente en frontend). Se puede delegar. |
| **R-02**: Dependencia de endpoints que pueden no coincidir exactamente con lo esperado | Revisar los schemas de respuesta de backend antes de escribir servicios. Si hay discrepancias, ajustar types. |
| **R-03**: El wizard de setup (6 pasos) es la pieza más compleja — puede requerir refactors | Aislar en su propio módulo. Si es muy grande, dividir en componentes por paso + contexto compartido. |
| **R-04**: Tablas con muchos datos (monitores, equipos) pueden ser lentas sin paginación server-side | TanStack Table soporta paginación server-side nativa. Los hooks pasan `page`/`pageSize` a la API. |
