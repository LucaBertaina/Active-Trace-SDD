## Why

Tras C-21 (shell + auth) y C-22 (features académico/docente), el frontend necesita las vistas de gestión que usan COORDINADOR y ADMIN: equipos docentes, avisos del sistema, tareas internas, monitores transversales, encuentros globales, coloquios y el setup de cuatrimestre. Sin estas features, el frontend cubre solo la mitad del producto. C-23 completa la experiencia de los roles de coordinación.

## What Changes

- **Nuevo feature module `features/coordinacion/`** con 7 sub-features:
  1. **equipos/** — gestión de equipos docentes (F4): mis equipos, admin usuarios, asignaciones individuales y masivas, clonar, vigencia, exportar
  2. **avisos/** — tablón de avisos (F3.5): ABM con alcance global/materia/cohorte, severidad, vigencia, acknowledgment
  3. **tareas/** — workflow de tareas internas (F8): mis tareas, admin global, asignar/delegar, comentarios, estados
  4. **monitores/** — monitor transversal de alumnos (F2.7, F2.9): vista COORDINADOR con filtros, exportación
  5. **encuentros/** — vista admin de encuentros (F6.5): tabla transversal con filtros
  6. **coloquios/** — gestión de coloquios (F7): dashboard métricas, convocatorias, import alumnos, agenda
  7. **setup-cuatrimestre/** — flujo guiado FL-03: wizard multi-paso

- **Nuevas rutas** en `App.tsx`: todas anidadas bajo `PermissionRoute` con permisos específicos (`equipos:*`, `avisos:*`, `tareas:*`, `coloquios:*`, `encuentros:*`, `monitores:*`)
- **Nuevos tipos compartidos** en `shared/types/`: tipos para equipos, avisos, tareas, encuentros, coloquios, estructura académica
- **Sin cambios en `shared/services/api.ts`** — se reutiliza el cliente Axios existente
- **Sin cambios en backend** — consume endpoints existentes de C-08, C-13, C-14, C-15, C-16, C-17

## Capabilities

### New Capabilities

- `equipos-docentes`: Gestión completa de equipos docentes — mis equipos, admin usuarios, asignaciones individuales, asignación masiva, clonar, vigencia, exportar
- `avisos-sistema`: ABM de avisos del sistema con alcance, severidad, vigencia, acknowledgment y publish/unpublish
- `tareas-internas`: Workflow de tareas — mis tareas, admin global, crear, delegar, comentarios, cambio de estado
- `monitores-transversales`: Vista COORDINADOR/ADMIN del estado de todos los alumnos con filtros y exportación
- `encuentros-admin`: Vista transversal de todos los encuentros del tenant con filtros por materia, docente y fecha
- `coloquios-gestion`: Panel de métricas, gestión de convocatorias, importación de alumnos habilitados, agenda consolidada
- `setup-cuatrimestre`: Wizard multi-paso para inicio de período académico (FL-03)

### Modified Capabilities

- *(ninguna — no se modifican specs existentes, solo se agregan nuevas)*

## Impact

- **Frontend**: ~15-20 nuevos archivos de página, ~30-40 componentes, ~15 servicios/hooks, ~5-7 tipos compartidos
- **Ruteo**: nuevas rutas en `App.tsx` bajo `PermissionRoute` con lazy loading
- **Dependencias**: ninguna nueva — Recharts, TanStack Table, React Hook Form, Zod, date-fns ya están instalados
- **Backend**: sin cambios — consume APIs existentes
- **Tests**: ~15-20 nuevos archivos de test con MSW para mock de API
