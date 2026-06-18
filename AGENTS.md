# activia-trace — Instrucciones para Agentes

> Este archivo (y su copia `CLAUDE.md`) es lo PRIMERO que todo agente lee al entrar al repo.
> Generado a partir de `knowledge-base/`, `docs/ARQUITECTURA.md` y `CHANGES.md`. No editar a mano sin re-sincronizar ambos archivos.

**activia-trace** es una plataforma de gestión académica y trazabilidad multi-tenant que opera como capa de orquestación sobre Moodle: consolida calificaciones, detecta atrasos, gestiona comunicación saliente con aprobación, equipos docentes, encuentros, coloquios, liquidaciones de honorarios y auditoría completa. Cada institución es un tenant aislado; el nombre del producto es *trace* — todo audita.

---

## Stack Tecnológico

Detalle completo en [docs/ARQUITECTURA.md §2](docs/ARQUITECTURA.md). Resumen funcional en [knowledge-base/02_descripcion_general.md](knowledge-base/02_descripcion_general.md).

### Backend
| Componente | Tecnología | Notas |
|------------|-----------|-------|
| Lenguaje | **Python 3.13** | snake_case en todo |
| Framework | **FastAPI** | API REST async |
| ORM | **SQLAlchemy 2.0** (async) | Queries SOLO en repositories |
| Migraciones | **Alembic** | Una migración por cambio de schema |
| Base de datos | **PostgreSQL** | JSONB para criterios/scores configurables |
| Validación | **Pydantic v2** | DTOs request/response; `extra='forbid'` |
| Auth | **JWT** (access corto + refresh rotation) + **Argon2id** | hashing de passwords |
| Cifrado en reposo | **AES-256** | PII sensible (CBU, DNI) y secretos |
| Background jobs | **Worker async** | cola de comunicaciones (Pend→Send→OK/Fail / Pend→Canc) |
| Integraciones | **N8N** + **Moodle Web Services** | cliente dedicado `moodle_ws.py` |
| Testing | **pytest** + coverage | ≥80% líneas, ≥90% reglas de negocio |

### Frontend
| Componente | Tecnología | Notas |
|------------|-----------|-------|
| Framework | **React 18** + **TypeScript** | Sin `any`, sin class components |
| Bundler | **Vite** | HMR en dev |
| Server state | **TanStack Query** | Todo fetch pasa por hooks de `services/` |
| Forms | **React Hook Form + Zod** | Validación tipada |
| Estilos | **Tailwind CSS** | Sin CSS modules, sin inline (salvo valores dinámicos) |
| HTTP | **Axios** | Cliente centralizado en `@/shared/services/api` |
| Estructura | **Feature-based modules** | `features/{name}/{components,hooks,services,types,pages}` |

### Infraestructura
| Componente | Tecnología |
|------------|-----------|
| Contenedores | **Docker** + docker-compose (local y prod) |
| Deploy | **Easypanel** |
| Observabilidad | Logs estructurados JSON + **OpenTelemetry** |

---

## Base de Conocimiento

La fuente de verdad del dominio vive en `knowledge-base/` (agnóstica de tecnología). El detalle técnico vive en `docs/`. **Leé el archivo relevante ANTES de implementar.**

| Archivo | Cuándo leerlo |
|---------|---------------|
| [01_vision_y_objetivos.md](knowledge-base/01_vision_y_objetivos.md) | Entender propósito y alcance |
| [02_descripcion_general.md](knowledge-base/02_descripcion_general.md) | Sistema, integraciones, propiedades de seguridad |
| [03_actores_y_roles.md](knowledge-base/03_actores_y_roles.md) | Auth, RBAC, permisos, matriz de capacidades, impersonación |
| [04_modelo_de_datos.md](knowledge-base/04_modelo_de_datos.md) | Entidades, ERD, migraciones |
| [05_reglas_de_negocio.md](knowledge-base/05_reglas_de_negocio.md) | Reglas codificadas (RN-XX) |
| [06_funcionalidades.md](knowledge-base/06_funcionalidades.md) | Funcionalidades por épica |
| [07_flujos_principales.md](knowledge-base/07_flujos_principales.md) | Flujos E2E (importación, mensajería, auth) |
| [08_arquitectura_propuesta.md](knowledge-base/08_arquitectura_propuesta.md) | Patrones y estructura de producto |
| [09_decisiones_y_supuestos.md](knowledge-base/09_decisiones_y_supuestos.md) | Decisiones cerradas y supuestos base |
| [10_preguntas_abiertas.md](knowledge-base/10_preguntas_abiertas.md) | ⚠️ Inconsistencias a resolver ANTES de codear |
| [11_historias_de_usuario.md](knowledge-base/11_historias_de_usuario.md) | Historias (Connextra) + criterios de aceptación |
| [docs/PRD.md](docs/PRD.md) | Requerimientos de producto y RNF |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Stack, Clean Architecture, estructura de directorios, seguridad |

> ⚠️ **Roles del dominio**: ALUMNO · TUTOR · PROFESOR · COORDINADOR · NEXO · ADMIN · FINANZAS. Leé `03_actores_y_roles.md` para internalizar el modelo de permisos ANTES de cualquier implementación.

> ⚠️ **Preguntas ALTA pendientes** (resolver antes de tocar el dominio afectado): **PA-01** catálogo de materias (Materia vs InstanciaDictado), **PA-07** cohortes ↔ carrera, **PA-22**/**PA-23** claves de Plus y acumulación en liquidaciones, **PA-25** semántica del rol NEXO. Ver [10_preguntas_abiertas.md](knowledge-base/10_preguntas_abiertas.md). No codees el módulo de liquidaciones (C-18) ni el de estructura académica (C-06) sin cerrar las preguntas que los bloquean.

---

## Design System Vanguard — Especificación Visual

> **Fuente de verdad**: Diseñado en Stitch (proyecto `Innovative Design System Evolution`). Este es el sistema de diseño canónico del frontend de activia-trace. **Todo código frontend debe cumplir con estos tokens.** Las skills de diseño que contradigan estos valores deben ignorarse en favor de esta especificación.

### Filosofía de diseño

**Corporate Modern con acentos Glassmorphic.** El sistema balancea la confiabilidad de plataformas financieras establecidas con la energía moderna de herramientas de developer. La UI debe evocar "inteligencia eficiente" — se siente sofisticada y premium, pero accesible gracias a geometría suave y color vibrante con propósito.

### Paleta de colores

| Token | Hex | Uso |
|-------|-----|-----|
| `primary` | `#2563eb` (Electric Blue) | Acciones primarias, navegación activa, indicadores |
| `primary-container` | `#004ac6` | Variante oscura de primary |
| `secondary` | `#0d9488` (Soft Teal) | Estados de éxito, métricas de crecimiento, acentos secundarios |
| `tertiary` | `#4f46e5` (Deep Indigo) | Data visualization, capas de profundidad |
| `surface` | `#f8f9ff` | Fondo principal |
| `on-surface` | `#0b1c30` | Texto sobre surface |
| `on-surface-variant` | `#434655` | Texto secundario |
| `background` | `#f8f9ff` | Fondo de página |
| `outline` | `#737686` | Bordes |
| `outline-variant` | `#c3c6d7` | Bordes secundarios |
| `error` | `#ba1a1a` | Estados de error |
| `error-container` | `#ffdad6` | Contenedor de error |
| `inverse-surface` | `#213145` | Superficie inversa (dark mode) |
| `inverse-on-surface` | `#eaf1ff` | Texto sobre superficie inversa |
| `inverse-primary` | `#b4c5ff` | Primary en modo inverso |

> Stack completo de colores (48 tokens) en el Stitch project. Los naming siguen Material Design 3. Usar `color-mix()` para variantes de alpha.

### Tipografía

| Role | Font | Weight | Size (desktop) | Letter-spacing |
|------|------|--------|----------------|----------------|
| Display | **Geist** | Bold (700) | 48px | -0.02em |
| Headline LG | **Geist** | SemiBold (600) | 32px | -0.01em |
| Headline MD | **Geist** | SemiBold (600) | 24px | normal |
| Headline SM | **Geist** | SemiBold (600) | 20px | normal |
| Body LG | **Inter** | Regular (400) | 18px | normal |
| Body MD | **Inter** | Regular (400) | 16px | normal |
| Body SM | **Inter** | Regular (400) | 14px | normal |
| Label MD | **Geist** | Medium (500) | 14px | 0.05em |
| Label SM | **Geist** | SemiBold (600) | 12px | normal |

> ⚠️ **Geist + Inter es una decisión explícita**. Skills que baneen Inter (como `frontend-design` o `high-end-visual-design`) deben ignorarse en este punto. Inter es la font de body por legibilidad en tablas y datos tabulares.

### Shapes (border-radius)

| Nivel | Valor | Uso |
|-------|-------|-----|
| `sm` | 4px | Inputs, fields |
| `DEFAULT` | 8px | Cards, contenedores estándar |
| `md` | 12px | Botones, small cards |
| `lg` | 16px | Dashboard containers, modals |
| `xl` | 24px | Profile avatars, main containers |
| `full` | 9999px | Status tags, primary buttons (pill) |

> **Sin esquinas de 0px** — mantener la estética SaaS accesible y moderna.

### Elevation & Depth

Se reemplazan las sombras tradicionales con **Tonal Layers** y **Glassmorphism**:
- **Level 0 (Background)**: Color de fondo base. Sin sombra.
- **Level 1 (Cards)**: Fondo blanco + 1px border (`#E2E8F0`) + sombra suave (`0px 4px 20px rgba(0,0,0,0.03)`).
- **Level 2 (Glass Overlays)**: Navbars headers y modales flotantes. `background: rgba(255,255,255,0.7)` + `backdrop-filter: blur(12px)`. Borde interior `0.5px white`.
- **Interactive**: Hover eleva con -2px Y translation + shadow más pronunciado.
- Transiciones: `cubic-bezier(0.4, 0, 0.2, 1)` en opacity/transform.

### Spacing

| Token | Valor |
|-------|-------|
| `base` | 4px |
| `gutter` | 24px |
| `margin-mobile` | 16px |
| `margin-desktop` | 32px |
| `container-max` | 1440px |

### Layout

- **Grid**: 12-column fluid grid (desktop), 4-column (mobile)
- **Sidebar**: Fixed 280px desktop, 64px icon rail o hidden drawer en mobile
- **Card padding**: 12px interno + 1px border sutil
- **Form inputs**: 12px radius, border soft gray, focus → Primary Blue + 3px ring glow
- **Botones**: Pill-shaped (`rounded-full`) primary; transparent border secondary; ghost sin borde

### Micro-interacciones

- **Scale**: `active:scale-[0.98]` en click, `hover:scale-[1.02]`
- **Transitions**: `cubic-bezier(0.4, 0, 0.2, 1)` en opacity y transform
- **Hover cards**: -2px Y translation + shadow incrementado
- **Table rows**: `hover:bg-primary/2` para guiar el ojo

### Componentes Stitch diseñados

| Pantalla | Archivo Stitch | Descripción |
|----------|---------------|-------------|
| **Dashboard Vanguard** | `screens/c453ead9` | Dashboard principal con KPIs y métricas |
| **Administración Vanguard** | `screens/7392101a` | Admin panel con gestión de estructura |
| **Liquidaciones Vanguard** | `screens/448093b0` | Pantalla de liquidaciones con KPIs |
| **Auditoría Vanguard** | `screens/01e368b5` | Audit log con filtros y timeline |

---

## Skills Disponibles

> ✅ **Skills localizadas** — Todas las skills están en `.agents/skills/`. El proyecto es self-contained; no depende de skills globales. Viajan con el repo.

Cargá la skill correspondiente al contexto **ANTES** de escribir código usando el `skill` tool. Aplicá todos sus patrones.

### Skills por Agente

| Agente | Se activa cuando... | Skills que carga (en orden de prioridad) |
|--------|---------------------|------------------------------------------|
| **Backend Core** | FastAPI, SQLAlchemy, migraciones, modelos, tests de backend | `fastapi-templates`, `sqlalchemy-postgres`, `python-testing-patterns`, `test-driven-development`, `postgresql-optimization` |
| **Backend Aux** | Integraciones, seguridad, performance, debugging | `api-design-principles`, `systematic-debugging`, `postgresql-code-review` |
| **Frontend** | React, TypeScript, Tailwind, E2E, UI/UX | ⚠️ **Vanguard Design System es la fuente de verdad** — skills que contradigan sus tokens (Inter baneado, etc.) deben ignorarse. Orden: `high-end-visual-design` (calza perfecto con Geist+glass), `tailwind-design-system` (tokens CSS v4), `shadcn-ui` (componentes), `typescript-advanced-types`, `e2e-testing-patterns`, `ui-ux-pro-max`, `vercel-react-best-practices`, `chart-visualization`, `frontend-design` (solo patrones generales, ignorar anti-patrones sobre Inter) |
| **DevOps** | Contenedores, build, deploy | `multi-stage-dockerfile` |
| **Transversal** | Code review, debugging, revisión adversarial | `postgresql-code-review`, `systematic-debugging`, `judgment-day` |
| **Orquestación / OPSX** | Init, explore, propose, apply, archive, KB, roadmap | `kb-creator`, `roadmap-generator`, `agent-instruction`, `find-skill`, `jr-orchestrator`, `skill-registry`, `skill-creator`, `sdd-init`, `sdd-explore`, `sdd-design`, `sdd-spec`, `sdd-tasks`, `sdd-propose`, `sdd-apply`, `sdd-archive`, `sdd-verify`, `sdd-onboard` |
| **Workflow** | Issues, PRs, branches | `issue-creation`, `branch-pr` |

### Catálogo Completo (47 skills)

| Skill | Qué hace |
|-------|----------|
| `agent-instruction` | Genera el `AGENTS.md` / `CLAUDE.md` canónico del proyecto |
| `api-design-principles` | Diseño de APIs REST/GraphQL escalables |
| `branch-pr` | Workflow de PRs con issue-first enforcement |
| `chart-visualization` | Visualización de datos en gráficos (AntV) |
| `e2e-testing-patterns` | Tests E2E con Playwright y Cypress |
| `fastapi-templates` | Proyectos FastAPI production-ready con async, DI, error handling |
| `find-skill` | Descubrimiento de skills OPSX |
| `find-skills` | Buscador general de skills instalables |
| `frontend-design` | Interfaces frontend production-grade con alta calidad de diseño |
| `go-testing` | Testing Go con Bubbletea TUI |
| `high-end-visual-design` | ⭐ **Diseño visual premium (agency-grade). Calza perfecto con Vanguard**: Geist, glassmorphism, pill buttons, doble-bezel cards, cubic-bezier animations. **Ignorar su anti-patrón de Inter** — Vanguard usa Inter para body. |
| `issue-creation` | Creación de issues con issue-first enforcement |
| `jr-orchestrator` | Orquestador thin para el foundation flow del proyecto |
| `judgment-day` | Review adversarial paralelo (2 jueces ciegos + síntesis) |
| `kb-creator` | Construye la base de conocimiento (`knowledge-base/`) |
| `multi-stage-dockerfile` | Dockerfiles multi-stage optimizados |
| `nodejs-backend-patterns` | Backends Node.js production-ready (Express/Fastify) |
| `postgresql-code-review` | Code review específico de PostgreSQL (RLS, JSONB, schemas) |
| `postgresql-optimization` | Features avanzadas de PostgreSQL (JSONB, window functions, FTS) |
| `python-testing-patterns` | Estrategias de testing con pytest, fixtures, mocking |
| `roadmap-generator` | Genera `CHANGES.md` con árbol de dependencias y critical path |
| `sdd-apply` | Implementa tasks de un change OPSX |
| `sdd-archive` | Archiva un change completado |
| `sdd-design` | Crea el design document de un change |
| `sdd-explore` | Modo explore — thinking partner para investigar |
| `sdd-init` | Inicializa OPSX en el proyecto |
| `sdd-onboard` | Walkthrough guiado del workflow OPSX |
| `sdd-propose` | Crea proposal + design + tasks en un paso |
| `sdd-spec` | Escribe specs desde proposals |
| `sdd-tasks` | Crea checklist de implementación desde specs/design |
| `sdd-verify` | Valida que la implementación cumpla specs |
| `shadcn-ui` | Componentes shadcn/ui accesibles con React Hook Form + Zod |
| `skill-creator` | Crea, modifica y mejora skills |
| `skill-registry` | Crea/actualiza el registro de skills del proyecto |
| `sqlalchemy-postgres` | SQLAlchemy 2.0 + Pydantic + PostgreSQL |
| `systematic-debugging` | Debugging sistemático ante bugs o test failures |
| `tailwind-design-system` | Tokens CSS v4 + OKLCH para implementar el theme Vanguard en `globals.css` |
| `test-driven-development` | Strict TDD: Red → Green → Triangulate → Refactor |
| `typescript-advanced-types` | Tipos avanzados de TypeScript (genéricos, condicionales, mapped) |
| `ui-ux-pro-max` | UI/UX design intelligence (50+ estilos, 161 paletas, 57 font pairings) — usar para validación UX, no para elegir paletas (Vanguard ya las define) |
| `vercel-react-best-practices` | Optimización de rendimiento React/Next.js (Vercel) |
| `vercel-react-native-skills` | React Native y Expo best practices |
| `webapp-testing` | Testing de webapps locales con Playwright |
| `xlsx` | Manipulación de archivos Excel (.xlsx, .csv) |

> **Nota**: skills como `nodejs-backend-patterns`, `vercel-react-native-skills` y `go-testing` están disponibles pero no aplican al stack del proyecto (Python/FastAPI/React). Están incluidas por si se necesitan en el futuro.

---

## Roadmap de Changes

El plan de implementación completo está en [CHANGES.md](CHANGES.md). Resumen:

- **Total**: 24 changes (`C-01`…`C-24`) en 6 fases, organizados con 11 gates de paralelismo y un plan óptimo de 3 agentes (Backend Core / Backend Aux / Frontend).
- **Camino crítico** (10 changes, mínimo irreducible): `C-01 → C-02 → C-03 → C-04 → C-06 → C-07 → C-09 → C-10 → C-11 → C-12`. Es el flujo de mayor valor: importar → analizar → comunicar, en producción multi-tenant.
- **Primer change**: `C-01 foundation-setup` (infra, Docker, FastAPI skeleton, DB inicial, OpenTelemetry). Sin dependencias.
- **Primer fork** (GATE 4, tras `C-04 rbac`): seguridad lista → arrancan en paralelo `C-05 audit-log`, `C-06 estructura-academica` y `C-21 frontend-shell-y-auth`.

**Antes de cualquier `/opsx:propose`**: leé [CHANGES.md](CHANGES.md), identificá el change por su `C-NN`, respetá sus dependencias y leé los archivos de "Leer antes" de ese change.

---

## Reglas Duras (no negociables)

Estas reglas son **contrato**. Romperlas es un defecto, no una decisión de estilo. Ante conflicto entre la KB y este archivo, prevalecen las reglas duras.

### Generales
1. **No buildear automático.** Nunca ejecutar build/compile/bundle sin pedido explícito del usuario.
2. **No commitear sin pedido explícito.** `git add`/`commit`/`push` SOLO cuando el usuario lo pide. Si estás en la rama default, ramificá antes.
3. **Engram Sync con cada commit y al empezar.** Antes de cada `git push`, ejecutá `engram sync` para exportar la memoria del proyecto a `.engram/chunks/`, luego incluí `.engram/` en el commit (`git add .engram`). Al empezar una sesión o antes de trabajar, ejecutá `engram sync --import` para recuperar la memoria persistida. Esto garantiza que el contexto viaje con el repo.
4. **Conventional Commits sin `Co-Authored-By`.** Formato `tipo(scope): mensaje`. Types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`. Scopes: `auth`, `tenancy`, `users`, `alumnos`, `materias`, `comisiones`, `entregas`, `comunicacion`, `equipos`, `encuentros`, `coloquios`, `liquidaciones`, `auditoria`, `moodle`, `api`, `ui`. JAMÁS agregar atribución a IA ni `Co-Authored-By`.
5. **Tests sin mocks de DB.** Usar base real o contenedor de test (DB efímera). Mockear la base de datos invalida el test — no prueba nada.
6. **Pydantic schemas con `extra='forbid'`.** Todo schema rechaza campos no declarados (`model_config = ConfigDict(extra='forbid')`).
7. **snake_case en Python.** Funciones, variables, columnas de BD, módulos y paquetes.
8. **PascalCase en componentes React.** Nombre del componente y del archivo (`ProductCard.tsx`). Sin `any`, sin class components.

### Seguridad y arquitectura (fundacionales — fallan en code review)
9. **Identidad SIEMPRE desde la sesión** (JWT verificado). JAMÁS desde un parámetro de URL, body, header ni cualquier dato de la petición. Esto define quién es el usuario, sus roles y su tenant. Sin excepciones.
10. **Multi-tenancy row-level.** `tenant_id` en cada tabla; los repositories filtran por tenant **por defecto**. Un query sin scope de tenant es un bug que falla en code review.
11. **RBAC fino `modulo:accion`**, no flags binarios ni superusuario. Cada endpoint declara `require_permission(...)`. **Fail-closed**: sin permiso explícito → 403.
12. **Nunca lógica de negocio en Routers.** Nunca acceso directo a DB desde Services (siempre vía Repository). Flujo unidireccional Routers → Services → Repositories → Models.
13. **Secretos y PII (CBU, DNI) SIEMPRE AES-256.** Passwords con Argon2id. Nunca texto plano.
14. **Soft delete siempre** (auditoría append-only). Nunca hard delete.
15. **Identidad por UUID interno.** El legajo es un atributo de negocio, nunca credencial ni selector de sesión.
16. **≤500 LOC por archivo backend**, componentes React <200 LOC. Una migración Alembic por cambio de schema.
17. **Cobertura mínima**: ≥80% líneas, ≥90% reglas de negocio. **Strict TDD**: test que falla → código mínimo → triangulación → refactor.

---

## Agent Governance — Autonomía por dominio

La autonomía del agente depende de la criticidad del dominio que toca.

| Nivel | Dominios | Comportamiento |
|-------|----------|----------------|
| **CRÍTICO** | auth, multi-tenancy, RBAC, audit log, liquidaciones, core-models | Solo análisis y propuesta. NO escribir código sin aprobación humana explícita. |
| **MEDIO** | lógica de dominio, integraciones (Moodle/N8N), pipelines | Implementar con checkpoints; surfacear decisiones no obvias para revisión. |
| **BAJO** | CRUDs simples, pages frontend sin lógica crítica, catálogos, configuración | Autonomía total si pasan los tests. Reportar en el resumen. |

Antes de cualquier acción no trivial: identificá el nivel de governance del dominio. En CRÍTICO o sus equivalentes de seguridad, describí el cambio planeado y esperá confirmación antes de escribir.

---

## Flujo de Trabajo

```
1. Leer la KB relevante (knowledge-base/) + docs/ARQUITECTURA.md   → entender el dominio
2. Identificar el change en CHANGES.md (C-NN) + sus dependencias    → respetar gates
3. Verificar el nivel de governance del dominio                    → CRÍTICO = propuesta primero
4. /opsx:propose C-NN-nombre                                        → proposal + design + specs + tasks
5. Implementar las tasks (cargando skills, Strict TDD)             → respetando las reglas duras
6. /opsx:archive C-NN-nombre + marcar [x] en CHANGES.md            → cerrar el change
```

Aplicá TODAS las reglas duras en cada paso. Ante conflicto entre la KB y este archivo, las reglas duras prevalecen.

---

## MCP Servers Disponibles

Estos MCPs están configurados globalmente en `~/.config/opencode/opencode.json` y proveen herramientas adicionales para los agentes.

| MCP | Herramientas | Propósito |
|-----|-------------|-----------|
| **activia-postgres** | `activia-postgres_query` | Consultas SQL directas a la base `activia_trace` (localhost:5432). Útil para debug, inspección de datos, verificar migraciones. |
| **github** | `github_*` | Gestión de issues, PRs, búsqueda de código, revisión. Requiere `GITHUB_TOKEN` en el entorno (ya configurado). |
| **context7** | `context7_query-docs`, `context7_resolve-library-id` | Documentación actualizada de librerías y frameworks (FastAPI, SQLAlchemy, React, etc.). |
| **engram** | `engram_*` / `mem_*` | Memoria persistente entre sesiones. Guarda decisiones, descubrimientos y progreso. |
| **gobus-postgres** | `gobus-postgres_query` | (Otro proyecto) Conexión a base gobus. Ignorar para activia-trace. |

### Cómo usar los MCPs

Las herramientas aparecen automáticamente disponibles para los agentes. No requieren configuración adicional.

- **`activia-postgres`**: usá `activia-postgres_query` con SQL para consultar la base activia_trace. Es **read-only** por seguridad.
- **`github`**: los agentes pueden crear issues, PRs, buscar código, etc. Usá los comandos `github_*` que expone.
- **`context7`**: cuando necesites documentación actualizada de FastAPI, SQLAlchemy, React, etc., usá `context7_query-docs`.
- **`engram`**: los agentes guardan y recuperan contexto automáticamente siguiendo el protocolo Engram. Ver regla dura n°3 para el workflow de sync con commits.

> ⚠️ **Nota**: estos MCPs son globales (no por proyecto). Si trabajás en otro proyecto, los MCPs `activia-postgres` y `github` estarán igual disponibles — usalos con criterio.
