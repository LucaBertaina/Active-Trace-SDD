import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/shared/contexts/AuthContext'
import { Toaster } from '@/shared/components/ui/sonner'
import { ProtectedRoute } from '@/shared/components/ProtectedRoute'
import { PermissionRoute } from '@/shared/components/PermissionRoute'
import AppLayout from '@/features/layout/components/AppLayout'
import LoginPage from '@/features/auth/pages/LoginPage'
import TwoFactorPage from '@/features/auth/pages/TwoFactorPage'
import ForgotPasswordPage from '@/features/auth/pages/ForgotPasswordPage'
import ResetPasswordPage from '@/features/auth/pages/ResetPasswordPage'
import NotFoundPage from '@/features/auth/pages/NotFoundPage'
import DashboardPage from '@/features/dashboard/pages/DashboardPage'
import ComisionListPage from '@/features/academico/pages/ComisionListPage'
import ComisionPage from '@/features/academico/pages/ComisionPage'
import { lazy, Suspense } from 'react'
import { Spinner } from '@/shared/components/Spinner'

// Lazy-loaded coordinacion pages
const CoordinacionDashboardPage = lazy(() => import('@/features/coordinacion/pages/CoordinacionDashboardPage'))
const EquiposDashboardPage = lazy(() => import('@/features/coordinacion/equipos/pages/EquiposDashboardPage'))
const AsignarPage = lazy(() => import('@/features/coordinacion/equipos/pages/AsignarPage'))
const ClonarPage = lazy(() => import('@/features/coordinacion/equipos/pages/ClonarPage'))
const AvisosListPage = lazy(() => import('@/features/coordinacion/avisos/pages/AvisosListPage'))
const AvisoFormPage = lazy(() => import('@/features/coordinacion/avisos/pages/AvisoFormPage'))
const MisTareasPage = lazy(() => import('@/features/coordinacion/tareas/pages/MisTareasPage'))
const TareasAdminPage = lazy(() => import('@/features/coordinacion/tareas/pages/TareasAdminPage'))
const CrearTareaPage = lazy(() => import('@/features/coordinacion/tareas/pages/CrearTareaPage'))
const MonitorGeneralPage = lazy(() => import('@/features/coordinacion/monitores/pages/MonitorGeneralPage'))
const EncuentrosAdminPage = lazy(() => import('@/features/coordinacion/encuentros/pages/EncuentrosAdminPage'))
const ColoquiosDashboardPage = lazy(() => import('@/features/coordinacion/coloquios/pages/ColoquiosDashboardPage'))
const SetupCuatrimestrePage = lazy(() => import('@/features/coordinacion/setup-cuatrimestre/pages/SetupCuatrimestrePage'))

function SuspensePage({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Spinner variant="full-page" size="lg" />}>
      {children}
    </Suspense>
  )
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function AppRoutes() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/auth/2fa" element={<TwoFactorPage />} />
        <Route path="/auth/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/auth/reset-password" element={<ResetPasswordPage />} />

        {/* Root redirect */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />

        {/* Protected routes */}
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />

            <Route
              path="/perfil"
              element={
                <div className="flex h-full items-center justify-center">
                  <p className="text-muted-foreground">Perfil — Próximamente</p>
                </div>
              }
            />

            <Route path="/academico" element={<ComisionListPage />} />
            <Route path="/academico/:materiaId" element={<ComisionPage />} />

            {/* Legacy redirects — keep for backward compat */}
            <Route path="/equipos" element={<Navigate to="/coordinacion/equipos" replace />} />
            <Route path="/comunicaciones" element={<Navigate to="/coordinacion/avisos" replace />} />

            {/* ============================================ */}
            {/* COORDINACIÓN — Módulo completo               */}
            {/* ============================================ */}
            <Route element={<PermissionRoute permission="equipos:leer" />}>
              <Route
                path="/coordinacion"
                element={
                  <SuspensePage>
                    <CoordinacionDashboardPage />
                  </SuspensePage>
                }
              />

              {/* Equipos Docentes */}
              <Route
                path="/coordinacion/equipos"
                element={
                  <SuspensePage>
                    <EquiposDashboardPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/equipos/asignar"
                element={
                  <SuspensePage>
                    <AsignarPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/equipos/clonar"
                element={
                  <SuspensePage>
                    <ClonarPage />
                  </SuspensePage>
                }
              />

              {/* Avisos */}
              <Route
                path="/coordinacion/avisos"
                element={
                  <SuspensePage>
                    <AvisosListPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/avisos/nuevo"
                element={
                  <SuspensePage>
                    <AvisoFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/avisos/:id/editar"
                element={
                  <SuspensePage>
                    <AvisoFormPage />
                  </SuspensePage>
                }
              />

              {/* Tareas */}
              <Route
                path="/coordinacion/tareas"
                element={
                  <SuspensePage>
                    <MisTareasPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/tareas/todas"
                element={
                  <SuspensePage>
                    <TareasAdminPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/coordinacion/tareas/nueva"
                element={
                  <SuspensePage>
                    <CrearTareaPage />
                  </SuspensePage>
                }
              />

              {/* Monitores */}
              <Route
                path="/coordinacion/monitores"
                element={
                  <SuspensePage>
                    <MonitorGeneralPage />
                  </SuspensePage>
                }
              />

              {/* Encuentros */}
              <Route
                path="/coordinacion/encuentros"
                element={
                  <SuspensePage>
                    <EncuentrosAdminPage />
                  </SuspensePage>
                }
              />

              {/* Coloquios */}
              <Route
                path="/coordinacion/coloquios"
                element={
                  <SuspensePage>
                    <ColoquiosDashboardPage />
                  </SuspensePage>
                }
              />

              {/* Setup Cuatrimestre */}
              <Route
                path="/coordinacion/setup"
                element={
                  <SuspensePage>
                    <SetupCuatrimestrePage />
                  </SuspensePage>
                }
              />
            </Route>
          </Route>
        </Route>

        {/* 404 */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </AuthProvider>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
        <Toaster richColors position="top-right" />
      </BrowserRouter>
    </QueryClientProvider>
  )
}
