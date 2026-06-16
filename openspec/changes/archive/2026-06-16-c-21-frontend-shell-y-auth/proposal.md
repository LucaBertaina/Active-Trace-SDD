## Why

activia-trace lleva 20 changes de backend — APIs, auth, RBAC, integraciones, audit log — pero no tiene una sola línea de frontend. Sin interfaz de usuario el producto no existe para el usuario final. Este change construye el **shell completo del SPA**: la base estructural sobre la que se montarán todas las features del frontend (C-22 academico-docente, C-23 coordinacion, C-24 auth-alumno). Sin C-21 ningún otro change de frontend puede empezar.

## What Changes

- **Nuevo proyecto frontend**: scaffolding React 18 + TypeScript + Vite en `frontend/`.
- **Estructura feature-based**: directorio `frontend/src/features/{name}/` con subdirectorios `components/`, `hooks/`, `services/`, `types/`, `pages/`.
- **Cliente HTTP centralizado**: Axios con interceptor JWT, refresh transparente de tokens, manejo de 401/403.
- **Auth pages**: Login, 2FA (TOTP), Forgot Password, Reset Password. Consumen endpoints de C-03.
- **Route guard**: componente que protege rutas por permiso (`requirePermission`). Redirige a login si no hay sesión.
- **Layout shell**: sidebar/menú adaptado a los permisos de la sesión actual. Logout button.
- **Logout**: consume `POST /api/v1/auth/logout` de C-03.
- **404 page**: "Not Found" para rutas no existentes.
- **Test suite**: login render, auth flow (mock), guard redirect sin sesión, refresh transparente.

## Capabilities

### New Capabilities
- `frontend-shell`: Scaffolding del proyecto frontend, configuración de build tooling (Vite, Tailwind, TypeScript), estructura feature-based, shared components (button, input, card, spinner, error-boundary).
- `http-client`: Cliente Axios centralizado con interceptor de auth, refresh transparente de tokens JWT, manejo de 401/403 con logout automático, tipado de responses con genéricos.
- `auth-login`: Página de login con email + password, validación con Zod, manejo de errores (credenciales inválidas, cuenta bloqueada, 2FA requerido), redirección post-login según rol.
- `auth-2fa`: Pantalla de verificación TOTP forzada cuando el servidor responde `2fa_required`. Input de 6 dígitos, validación, manejo de errores.
- `auth-password-recovery`: Flujo completo de recuperación de contraseña: solicitud de reset (ingreso de email), notificación de envío, restablecimiento con token + nueva contraseña.
- `auth-logout`: Botón/logout en layout que consume `POST /api/v1/auth/logout` e invalida sesión local.
- `auth-guard`: Ruteo protegido: componente `<ProtectedRoute>` que verifica sesión y redirige a login si no autenticado. Ruteo por permiso: componente `<PermissionRoute>` que verifica permisos específicos y redirige a 403 si no autorizado.
- `layout-shell`: Layout principal con sidebar de navegación (adaptado a permisos), header con info del usuario, main content area, footer minimal. Sidebar colapsable.

### Modified Capabilities
- Ninguna. Es el primer change de frontend; no hay capabilities previas.

## Impact

- **Nuevo directorio raíz**: `frontend/` con su propio `package.json`, `tsconfig.json`, `vite.config.ts`, `tailwind.config.*`, `index.html`.
- **Nuevas dependencias** (npm): react@18, react-dom@18, react-router-dom@6, @tanstack/react-query, react-hook-form, @hookform/resolvers, zod, axios, tailwindcss, postcss, autoprefixer, lucide-react (iconos).
- **Dev dependencies**: typescript, @types/react, @types/react-dom, vite, @vitejs/plugin-react, vitest, @testing-library/react, @testing-library/jest-dom, jsdom, tailwindcss, postcss, autoprefixer.
- **Backend**: ningún cambio. C-21 es puramente frontend, consume endpoints existentes de C-03 y C-04.
- **Configuración CI/CD**: potenciales ajustes al pipeline para build + test del frontend.
- **Docker**: posible nuevo stage para servir el SPA build en producción.
