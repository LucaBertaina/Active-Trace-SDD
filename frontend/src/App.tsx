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

// Lazy-loaded finanzas pages
const LiquidacionesPeriodoPage = lazy(() => import('@/features/finanzas/pages/LiquidacionesPeriodoPage'))
const LiquidacionDetailPage = lazy(() => import('@/features/finanzas/pages/LiquidacionDetailPage'))
const HistorialLiquidacionesPage = lazy(() => import('@/features/finanzas/pages/HistorialLiquidacionesPage'))
const GrillaSalarialPage = lazy(() => import('@/features/finanzas/pages/GrillaSalarialPage'))
const FacturasPage = lazy(() => import('@/features/finanzas/pages/FacturasPage'))

// Lazy-loaded admin pages
const AdminDashboardPage = lazy(() => import('@/features/admin/pages/AdminDashboardPage'))
const CarrerasListPage = lazy(() => import('@/features/admin/pages/CarrerasListPage'))
const CarreraFormPage = lazy(() => import('@/features/admin/pages/CarreraFormPage'))
const CohortesListPage = lazy(() => import('@/features/admin/pages/CohortesListPage'))
const CohorteFormPage = lazy(() => import('@/features/admin/pages/CohorteFormPage'))
const MateriasListPage = lazy(() => import('@/features/admin/pages/MateriasListPage'))
const MateriaFormPage = lazy(() => import('@/features/admin/pages/MateriaFormPage'))
const UsuariosListPage = lazy(() => import('@/features/admin/pages/UsuariosListPage'))
const UsuarioFormPage = lazy(() => import('@/features/admin/pages/UsuarioFormPage'))
const AuditoriaDashboardPage = lazy(() => import('@/features/admin/pages/AuditoriaDashboardPage'))
const AuditoriaLogPage = lazy(() => import('@/features/admin/pages/AuditoriaLogPage'))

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
            <Route path="/liquidaciones" element={<Navigate to="/finanzas/liquidaciones" replace />} />
            <Route path="/auditoria" element={<Navigate to="/admin/auditoria" replace />} />

            {/* ============================================ */}
            {/* FINANZAS — Módulo de liquidaciones          */}
            {/* ============================================ */}
            <Route element={<PermissionRoute permission="liquidaciones:ver" />}>
              <Route
                path="/finanzas/liquidaciones"
                element={
                  <SuspensePage>
                    <LiquidacionesPeriodoPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/finanzas/liquidaciones/:id"
                element={
                  <SuspensePage>
                    <LiquidacionDetailPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/finanzas/liquidaciones/historial"
                element={
                  <SuspensePage>
                    <HistorialLiquidacionesPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/finanzas/grilla-salarial"
                element={
                  <SuspensePage>
                    <GrillaSalarialPage />
                  </SuspensePage>
                }
              />
            </Route>

            <Route element={<PermissionRoute permission="liquidaciones:gestionar-facturas" />}>
              <Route
                path="/finanzas/facturas"
                element={
                  <SuspensePage>
                    <FacturasPage />
                  </SuspensePage>
                }
              />
            </Route>

            {/* ============================================ */}
            {/* ADMIN — Estructura académica                  */}
            {/* ============================================ */}
            <Route element={<PermissionRoute permission="estructura:gestionar" />}>
              <Route
                path="/admin"
                element={
                  <SuspensePage>
                    <AdminDashboardPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/carreras"
                element={
                  <SuspensePage>
                    <CarrerasListPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/carreras/nuevo"
                element={
                  <SuspensePage>
                    <CarreraFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/carreras/:id/editar"
                element={
                  <SuspensePage>
                    <CarreraFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/cohortes"
                element={
                  <SuspensePage>
                    <CohortesListPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/cohortes/nuevo"
                element={
                  <SuspensePage>
                    <CohorteFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/cohortes/:id/editar"
                element={
                  <SuspensePage>
                    <CohorteFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/materias"
                element={
                  <SuspensePage>
                    <MateriasListPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/materias/nuevo"
                element={
                  <SuspensePage>
                    <MateriaFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/materias/:id/editar"
                element={
                  <SuspensePage>
                    <MateriaFormPage />
                  </SuspensePage>
                }
              />
            </Route>

            <Route element={<PermissionRoute permission="usuarios:gestionar" />}>
              <Route
                path="/admin/usuarios"
                element={
                  <SuspensePage>
                    <UsuariosListPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/usuarios/nuevo"
                element={
                  <SuspensePage>
                    <UsuarioFormPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/usuarios/:id/editar"
                element={
                  <SuspensePage>
                    <UsuarioFormPage />
                  </SuspensePage>
                }
              />
            </Route>

            <Route element={<PermissionRoute permission="auditoria:ver" />}>
              <Route
                path="/admin/auditoria"
                element={
                  <SuspensePage>
                    <AuditoriaDashboardPage />
                  </SuspensePage>
                }
              />
              <Route
                path="/admin/auditoria/log"
                element={
                  <SuspensePage>
                    <AuditoriaLogPage />
                  </SuspensePage>
                }
              />
            </Route>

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
