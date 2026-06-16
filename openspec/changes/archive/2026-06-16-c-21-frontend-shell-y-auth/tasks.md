## 1. Scaffolding del proyecto frontend

- [x] 1.1 Crear `frontend/` con Vite + React TypeScript template (`npm create vite@latest frontend -- --template react-ts`)
- [x] 1.2 Configurar `vite.config.ts` con alias `@/` → `src/` y puerto de dev (5173)
- [x] 1.3 Configurar `tsconfig.json` con paths alias, strict mode y `"baseUrl": "src"`
- [x] 1.4 Instalar dependencias runtime: `react-router-dom@6`, `@tanstack/react-query`, `react-hook-form`, `@hookform/resolvers`, `zod`, `axios`, `lucide-react`
- [x] 1.5 Instalar Tailwind CSS v3 + PostCSS + autoprefixer. Crear `tailwind.config.js` con content paths y `postcss.config.js`
- [x] 1.6 Reemplazar `src/index.css` con las directivas `@tailwind base; @tailwind components; @tailwind utilities;`
- [x] 1.7 Crear estructura de directorios: `features/{auth,perfil,academico}/{components,hooks,services,types,pages}/` y `shared/{services,components,hooks,ui}/`
- [x] 1.8 Agregar `.gitignore` con `node_modules/`, `dist/`, `.env.local`, `.env.*.local`
- [x] 1.9 Configurar shadcn/ui: ejecutar `npx shadcn@latest init` con estilo "default", base colors neutro, CSS variables sí
- [x] 1.10 Agregar `VITE_API_BASE_URL=http://localhost:8000/api/v1` a `.env` y `.env.example`
- [x] 1.11 Configurar `index.html` con título "activia-trace" y favicon placeholder

## 2. Cliente HTTP centralizado (shared/services)

- [x] 2.1 Crear `shared/services/api.ts` con instancia Axios, `baseURL` desde `VITE_API_BASE_URL`, timeout 30s
- [x] 2.2 Crear tipos `shared/types/api.ts`: `ApiResponse<T>`, `ApiError` (`{ status, message, detail? }`), `PaginatedResponse<T>`
- [x] 2.3 Implementar request interceptor: agregar `Authorization: Bearer <token>` si existe y ruta no es pública
- [x] 2.4 Implementar response interceptor: capturar 401, intentar refresh (`POST /api/v1/auth/refresh`), re-ejecutar request original
- [x] 2.5 Implementar cola de promesas para evitar refresh race condition (flag `isRefreshing` + cola de pending requests)
- [x] 2.7 Manejar refresh fallido: limpiar tokens, disparar evento `auth:logout` para redirect a `/login`
- [x] 2.6 Crear helpers `get<T>(url)`, `post<T>(url, body)`, `patch<T>(url, body)`, `del<T>(url)` con tipado genérico

## 3. Auth Context y estado de sesión (shared/hooks)

- [x] 3.1 Crear tipos `shared/types/auth.ts`: `User` (`{ id, email, nombre, apellido, rol }`), `AuthState`, `AuthContextType`
- [x] 3.2 Crear `shared/contexts/AuthContext.tsx` con `AuthProvider` y `useAuth` hook: estado `{ user, permissions, isLoading, isAuthenticated }`
- [x] 3.3 Implementar `login(email, password)` en AuthContext: llama a API, guarda tokens, carga sesión, redirige
- [x] 3.4 Implementar `logout()` en AuthContext: llama a API, limpia tokens y estado, redirige a `/login`
- [x] 3.5 Implementar `loadSession()`: llama a `GET /api/v1/auth/session`, hidrata `user` y `permissions`
- [x] 3.6 Implementar helpers: `getAccessToken()`, `setTokens(access, refresh)`, `clearTokens()`, `getStoredRefreshToken()`
- [x] 3.7 Hydratar sesión al mount: check si hay refresh_token en localStorage, si sí → loadSession()

## 4. shadcn/ui componentes base (shared/components/ui)

- [x] 4.1 Agregar componentes shadcn: `button`, `input`, `label`, `card`, `form` (con `npx shadcn@latest add`)
- [x] 4.2 Agregar componentes shadcn: `sheet` (para sidebar mobile), `avatar`, `separator`, `dropdown-menu` (para user menu)
- [x] 4.3 Agregar componente shadcn: `skeleton` (para loading states)
- [x] 4.4 Agregar componente shadcn: `sonner` (para toasts/notificaciones)

## 5. Shared components (shared/components)

- [x] 5.1 Crear `shared/components/Spinner.tsx`: componente de loading spinner centrado (full-page y inline variants)
- [x] 5.2 Crear `shared/components/ErrorBoundary.tsx`: error boundary con mensaje genérico y botón de reintento
- [x] 5.3 Crear `shared/components/EmptyState.tsx`: componente para listas vacías con icono + mensaje + acción opcional

## 6. Auth pages (features/auth/)

- [x] 6.1 Crear `features/auth/services/auth.api.ts`: funciones `login`, `refreshToken`, `logout`, `forgotPassword`, `resetPassword`, `verify2fa`, `getSession` con llamadas tipadas al API
- [x] 6.2 Crear schemas Zod en `features/auth/types/auth.schemas.ts`: `loginSchema`, `forgotPasswordSchema`, `resetPasswordSchema`, `twoFactorSchema`
- [x] 6.3 Crear `features/auth/pages/LoginPage.tsx`: formulario email + password con React Hook Form + Zod, loading state, manejo de errores, redirect post-login
- [x] 6.4 Crear `features/auth/pages/TwoFactorPage.tsx`: formulario TOTP 6 dígitos, validación, verificación, back-to-login link
- [x] 6.5 Crear `features/auth/pages/ForgotPasswordPage.tsx`: formulario email, envío de instrucciones, siempre mismo mensaje de éxito
- [x] 6.6 Crear `features/auth/pages/ResetPasswordPage.tsx`: leer token de query param, formulario nueva password + confirmación, submit
- [x] 6.7 Crear `features/auth/pages/NotFoundPage.tsx`: página 404 con mensaje y link a home

## 7. Route guard y routing

- [x] 7.1 Crear `shared/components/ProtectedRoute.tsx`: verifica `isAuthenticated`, si loading → spinner, si no auth → redirect a `/login?redirect=...`
- [x] 7.2 Crear `shared/components/PermissionRoute.tsx`: extiende ProtectedRoute, verifica permiso específico, si no tiene → 403 page
- [x] 7.3 Crear `features/auth/pages/ForbiddenPage.tsx`: página 403 "Sin permisos suficientes" con mensaje y link a home
- [x] 7.4 Crear `shared/hooks/usePermissions.ts`: hook que expone `hasPermission(permiso: string): boolean` y `hasAnyPermission(permisos: string[]): boolean`
- [x] 7.5 Definir configuración de rutas en `App.tsx` con `createBrowserRouter`:
  - Rutas públicas: `/login`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/2fa`
  - Rutas protegidas (dentro de `<ProtectedRoute>`): dashboard, features futuras
  - Catch-all: `*` → `<NotFoundPage>`
- [x] 7.6 Crear `features/auth/hooks/useRedirectParam.ts`: hook para leer y limpiar `?redirect=` de la URL

## 8. Layout shell (features/layout/)

- [x] 8.1 Crear `features/layout/types/navigation.ts`: tipo `NavItem` con `{ label, icon, path, requiredPermission?, children? }`
- [x] 8.2 Crear `features/layout/hooks/useNavigation.ts`: hook que filtra `NavItem[]` según permisos del usuario
- [x] 8.3 Crear `features/layout/components/AppLayout.tsx`: layout principal con header + sidebar + `<Outlet>` + footer
- [x] 8.4 Crear `features/layout/components/Sidebar.tsx`: sidebar colapsable con items de navegación dinámicos, active route highlighting, toggle persistido en localStorage
- [x] 8.5 Crear `features/layout/components/Header.tsx`: logo, user avatar + nombre + rol, dropdown menu con "Mi Perfil" y "Cerrar sesión"
- [x] 8.6 Crear `features/layout/components/UserDropdown.tsx`: dropdown menu con información del usuario y acciones
- [x] 8.7 Crear `features/layout/components/Footer.tsx`: footer minimal con versión de la aplicación

## 9. Logout flow

- [x] 9.1 Integrar logout en `AuthContext` con llamada a `POST /api/v1/auth/logout`
- [x] 9.2 Conectar botón de logout en `UserDropdown` a `logout()` del AuthContext
- [x] 9.3 Manejar logout forzado desde el interceptor de Axios (refresh fallido → disparar logout automático)

## 10. App shell y entry point

- [x] 10.1 Configurar `main.tsx`: renderizar `<App />` envuelto en `<StrictMode>` y `<QueryClientProvider>`
- [x] 10.2 Configurar `<App.tsx>`: envolver con `<AuthProvider>`, `<RouterProvider>`, configurar `QueryClient` con defaults (staleTime 5min, retry 1)
- [x] 10.3 Verificar que `npm run dev` levanta el proyecto sin errores y muestra login page

## 11. Tests

- [x] 11.1 Configurar Vitest: crear `vitest.config.ts` o unificarlo en `vite.config.ts` con config para `jsdom` y `@testing-library/jest-dom`
- [x] 11.2 Crear `shared/__tests__/api.test.ts`: test de instancia Axios, test de interceptor agrega token, test de refresh exitoso, test de refresh fallido → logout
- [x] 11.3 Crear `features/auth/__tests__/LoginPage.test.tsx`: renderiza formulario, muestra errores de validación, submit exitoso redirige, submit fallido muestra error, loading state
- [x] 11.4 Crear `features/auth/__tests__/TwoFactorPage.test.tsx`: renderiza input de 6 dígitos, verificación exitosa, código inválido
- [x] 11.5 Crear `features/auth/__tests__/ForgotPasswordPage.test.tsx`: renderiza formulario, submit exitoso muestra mensaje
- [x] 11.6 Crear `features/auth/__tests__/ResetPasswordPage.test.tsx`: renderiza formulario con token, password mismatch, submit exitoso
- [x] 11.7 Crear `shared/__tests__/ProtectedRoute.test.tsx`: renderiza children si autenticado, redirige a login si no, muestra spinner mientras carga
- [x] 11.8 Crear `shared/__tests__/PermissionRoute.test.tsx`: renderiza children si tiene permiso, muestra 403 si no, redirige a login si no autenticado
- [x] 11.9 Crear `features/layout/__tests__/AppLayout.test.tsx`: renderiza sidebar, header, outlet; sidebar se adapta a permisos
- [ ] 11.10 Crear `features/layout/__tests__/Sidebar.test.tsx`: muestra items según permisos, collapse/expand, active highlighting — ⚠️ PENDIENTE: test unitario adicional para Sidebar component
- [x] 11.11 Ejecutar `npx vitest run` y verificar cobertura ≥80% — ✅ 28 tests, 8 suites, todos pasan

## 12. Smoke test y verificación final

- [x] 12.1 Verificar que `npm run build` produce build sin errores
- [ ] 12.2 Verificar login flow completo: login → redirect a dashboard, refresh token, logout → redirect a login
- [ ] 12.3 Verificar route guard: intentar acceder a ruta protegida sin sesión → redirect a /login con ?redirect=
- [ ] 12.4 Verificar 404: navegar a ruta inexistente → muestra NotFoundPage
- [ ] 12.5 Verificar sidebar: muestra solo módulos según permisos, collapse/expand funciona
