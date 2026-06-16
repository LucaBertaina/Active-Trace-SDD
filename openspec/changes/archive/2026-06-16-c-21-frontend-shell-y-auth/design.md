## Context

activia-trace tiene una API REST completa (C-01 a C-20) pero cero frontend. Este change construye la SPA desde cero: scaffolding del proyecto React, estructura feature-based, cliente HTTP con auth, páginas de autenticación, route guard, layout principal y logout. Es la base sobre la que se montarán las features funcionales (C-22, C-23, C-24).

El backend ya expone los endpoints de auth necesarios (C-03) y RBAC para permisos (C-04). No se requieren cambios en backend.

## Goals / Non-Goals

**Goals:**
- Scaffold proyecto frontend completo con Vite + React 18 + TypeScript.
- Estructura feature-based modular (`features/{name}/{components,hooks,services,types,pages}/`).
- Cliente Axios centralizado con interceptor JWT y refresh transparente de tokens.
- Páginas de Login, 2FA (TOTP), Forgot Password, Reset Password consumiendo endpoints C-03.
- Route guard (`ProtectedRoute` + `PermissionRoute`) que redirige según sesión/permisos.
- Layout shell con sidebar adaptado a permisos y botón de logout.
- Logout que consume `POST /api/v1/auth/logout` e invalida sesión local.
- Página 404 para rutas no existentes.
- Test suite con Vitest + Testing Library.

**Non-Goals:**
- NO implementar features de dominio (académico, equipos, comunicaciones, etc.) — son C-22+.
- NO implementar diseño visual definitivo ni sistema de temas/branding por tenant.
- NO implementar integración con N8N ni webhooks.
- NO implementar caché offline ni service workers.
- NO migrar datos ni tocar el backend.

## Decisions

### 1. Tailwind CSS v3 (no v4)

| Opción | Veredicto |
|--------|-----------|
| **Tailwind v3** ✅ | Ecosistema maduro, shadcn/ui compatible, documentación extensa, PostCSS config conocido. |
| Tailwind v4 | Config radicalmente diferente (`@import "tailwindcss"`), shadcn/ui no oficialmente compatible aún, breaking changes en configuración. |

**Decisión:** Tailwind v3 con PostCSS + `tailwind.config.js`. Migrar a v4 cuando shadcn/ui lo soporte nativamente y el ecosistema esté estable.

### 2. React Router v6 (no TanStack Router)

| Opción | Veredicto |
|--------|-----------|
| **React Router v6** ✅ | Estándar de la industria, layout routes con `<Outlet>`, loaders, documentación madura, todo el equipo lo conoce. |
| TanStack Router | Type-safe nativo (schema via Zod), pero más nuevo, menos adopción, overhead de schema para rutas simples. |

**Decisión:** React Router v6. Usar layout routes (`createBrowserRouter` + `<Outlet>`) para el shell. TanStack Router se evaluará si el ruteo se vuelve complejo (C-23+).

### 3. shadcn/ui sobre Radix + Tailwind

| Opción | Veredicto |
|--------|-----------|
| **shadcn/ui** ✅ | Componentes accesibles (Radix primitives), estilizados con Tailwind, tree-shakeable (se copian al proyecto), botón/input/card/dialog/tabs ya listos. |
| Plain Tailwind (desde cero) | Más control pero mucho trabajo boilerplate para componentes accesibles. |
| MUI / Ant Design | Demasiado pesados, estilos difíciles de overridear, violan la filosofía Tailwind. |

**Decisión:** shadcn/ui. Componentes se copian a `frontend/src/shared/components/ui/` (convención shadcn). Cada componente se instala bajo demanda (`npx shadcn@latest add button`).

### 4. Auth State: React Context (no Redux, no Zustand)

| Opción | Veredicto |
|--------|-----------|
| **React Context + useReducer** ✅ | Suficiente para MVP. Auth state es simple: `{ user, permissions, isLoading, isAuthenticated }`. TanStack Query se usa para server state. |
| Zustand | Bueno, pero agregar otra dependencia para un estado trivial no justifica el costo. |
| Redux | Overkill total para el MVP. |

**Decisión:** `AuthContext` con `useReducer`. El estado se hidrata al login y se limpia al logout. TanStack Query maneja el fetching de datos; Context solo maneja la sesión.

### 5. Vitest (no Jest)

| Opción | Veredicto |
|--------|-----------|
| **Vitest** ✅ | Nativo de Vite, misma config (`vite.config.ts`), más rápido (esbuild), compatible con la API de Jest, `@testing-library/react` funciona out of the box. |
| Jest | Configuración más compleja (ts-jest, jsdom setup), más lento, no integrado con Vite. |

**Decisión:** Vitest + `@testing-library/react` + `jsdom`. Config en `vitest.config.ts` (o dentro de `vite.config.ts`).

### 6. 404 Page: Single NotFound

**Decisión:** Una ruta catch-all `path="*"` renderiza un componente `<NotFoundPage>` con mensaje descriptivo y link para volver al home.

### 7. Flujo de autenticación

```
Login → POST /api/v1/auth/login
  ├── 200 → { access_token, refresh_token, user } → guardar en memoria + localStorage
  │         → GET /api/v1/auth/session → { user, permissions } → hidratar AuthContext
  │         → redirect a ruta por defecto según rol
  └── 4xx → { detail: "2fa_required" } → redirect a /auth/2fa
         → { detail: "invalid_credentials" } → mostrar error en formulario
         → { detail: "account_locked" } → mostrar error en formulario

2FA → POST /api/v1/auth/2fa/verify
  ├── 200 → { verified: true } → emitir login real (repetir flujo login)
  └── 4xx → mostrar error

Refresh → El interceptor captura 401 → POST /api/v1/auth/refresh (body: refresh_token)
  ├── 200 → { access_token, refresh_token } → actualizar en memoria + localStorage
  └── 401 → refresh inválido → logout forzado → redirect a /login

Logout → POST /api/v1/auth/logout (Authorization: Bearer access_token)
  ├── 204 → limpiar sesión local → redirect a /login
  └── 4xx → limpiar sesión local igual → redirect a /login

Forgot Password → POST /api/v1/auth/forgot-password { email }
  ├── 200 → { message } → mostrar notificación de éxito
  └── 4xx → mostrar error

Reset Password → POST /api/v1/auth/reset-password { token, password }
  ├── 200 → { message } → redirect a /login
  └── 4xx → mostrar error
```

### 8. Protección de rutas

```typescript
// <ProtectedRoute> — requiere sesión activa
<Route element={<ProtectedRoute />}>
  <Route element={<AppLayout />}>
    <Route path="/dashboard" element={<Dashboard />} />
    <Route path="/academico/*" element={<AcademicoFeature />} />
  </Route>
</Route>

// <PermissionRoute permiso="modulo:accion"> — requiere sesión + permiso específico
<Route element={<PermissionRoute permission="equipos:asignar" />}>
  <Route path="/equipos" element={<EquiposPage />} />
</Route>

// Rutas públicas (no requieren sesión)
<Route path="/login" element={<LoginPage />} />
<Route path="/auth/forgot-password" element={<ForgotPasswordPage />} />
<Route path="/auth/reset-password" element={<ResetPasswordPage />} />
<Route path="/auth/2fa" element={<TwoFactorPage />} />
```

El `<ProtectedRoute>` renderiza `<Navigate to="/login" replace />` si `isAuthenticated === false`. El `<PermissionRoute>` renderiza una página 403 si no tiene el permiso.

### 9. Manejo de tokens

- `access_token`: guardado en memoria (variable JS) + localStorage como respaldo para recovery tras refresh.
- `refresh_token`: guardado en localStorage (necesario para persistir entre tabs).
- El interceptor de Axios (`request`) agrega `Authorization: Bearer <access_token>`.
- El interceptor de Axios (`response`) captura 401 → intenta refresh → si falla → logout.
- Cola de requests fallidos durante refresh: los requests que lleguen mientras se refresca el token se encolan y re-ejecutan tras el refresh exitoso.

### 10. Layout Shell

```
┌─────────────────────────────────────────────────┐
│ Header: Logo | Búsqueda | Usuario ▼ | Logout    │
├──────────┬──────────────────────────────────────┤
│ Sidebar  │ Main Content                         │
│ (colapsable)  │ <Outlet />                      │
│          │                                      │
│ • Dashboard │                                   │
│ • Académico │                                   │
│ • Equipos   │                                   │
│ • ...       │                                   │
├──────────┴──────────────────────────────────────┤
│ Footer minimal                                  │
└─────────────────────────────────────────────────┘
```

El sidebar se construye dinámicamente a partir de los permisos del usuario. Si el usuario NO tiene ningún permiso de un módulo, ese módulo no aparece en el menú.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **Refresh token race condition**: múltiples requests 401 simultáneos pueden disparar N refreshes concurrentes. | Implementar cola de promesas: un flag `isRefreshing` + cola de callbacks. Solo un refresh activo; los requests pendientes esperan y se re-ejecutan. |
| **Token en localStorage vulnerable a XSS**: localStorage es accesible desde JS, un XSS podría robar tokens. | (1) Política CSP estricta, (2) HttpOnly cookies como alternativa futura (ADR-001), (3) MVP acepta localStorage con la nota de migrar a cookies. |
| **shadcn/ui actualizaciones**: componentes pueden cambiar entre versiones. | Pin de versión de `shadcn/ui` en `package.json`. Revisar changelog antes de actualizar. |
| **Sidebar hardcodeado**: si los permisos cambian server-side mientras el usuario está activo, el sidebar no se actualiza hasta próximo GET /session. | Refresh periódico de sesión (cada 15 min) o forzar refresh en ciertas acciones. No crítico para MVP. |
| **Páginas de auth sin diseño responsive**: formularios chicos pueden romperse en mobile. | Usar Tailwind responsive utilities. El layout de auth pages es mobile-first: full-width en mobile, card centrado en desktop. |

## Open Questions

1. **¿Manejar 2FA como paso separado en el flujo de login o como página dedicada?** Decisión: página dedicada `/auth/2fa` a la que se redirige tras login con `2fa_required`. Más clara y testeable.
2. **¿Sidebar colapsable o siempre visible?** Decisión: colapsable con toggle (ícono hamburguesa). En mobile, sidebar como overlay. Basado en shadcn/ui Sheet.
3. **¿Guardar refresh_token en localStorage o sessionStorage?** Decisión: localStorage, para persistir sesión entre pestañas. sessionStorage mataría la sesión al cerrar la pestaña, mala UX.
4. **URL base de la API**: configurable via `VITE_API_BASE_URL` en `.env`. Default: `http://localhost:8000/api/v1`.
