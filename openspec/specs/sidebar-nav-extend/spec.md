# sidebar-nav-extend Specification

## Purpose
TBD - created by archiving change c-24-frontend-finanzas-y-admin. Update Purpose after archive.
## Requirements
### Requirement: Navegación lateral con sección Admin

El sistema SHALL agregar un item "Admin" en el sidebar que agrupe estructura académica, usuarios y panel de auditoría.

#### Scenario: Sidebar muestra Admin con permiso
- **WHEN** el usuario tiene el permiso `estructura:gestionar` o `usuarios:gestionar` o `auditoria:ver`
- **THEN** el sidebar muestra el item "Admin" con ícono `Settings`
- **THEN** al hacer clic, navega a `/admin`

#### Scenario: Sidebar oculta Admin sin permiso
- **WHEN** el usuario NO tiene ninguno de los permisos de admin
- **THEN** el sidebar NO muestra el item "Admin"

### Requirement: Navegación lateral con sección Finanzas

El sistema SHALL redirigir el item existente "Liquidaciones" a la nueva ruta `/finanzas/liquidaciones`.

#### Scenario: Sidebar actualiza ruta de Liquidaciones
- **WHEN** el usuario tiene el permiso `liquidaciones:ver`
- **THEN** el sidebar muestra el item "Liquidaciones" con ícono `DollarSign`
- **THEN** al hacer clic, navega a `/finanzas/liquidaciones` (no a `/liquidaciones`)

### Requirement: Redirección de rutas legacy

El sistema SHALL redirigir rutas legacy de liquidaciones y auditoría a las nuevas rutas.

#### Scenario: Redirección /liquidaciones
- **WHEN** el usuario navega a `/liquidaciones`
- **THEN** el sistema redirige a `/finanzas/liquidaciones`

#### Scenario: Redirección /auditoria
- **WHEN** el usuario navega a `/auditoria`
- **THEN** el sistema redirige a `/admin/auditoria`

### Requirement: AdminDashboard como landing page

El sistema SHALL mostrar un dashboard de admin en `/admin` con cards de acceso rápido a cada sub-sección.

#### Scenario: Dashboard de admin
- **WHEN** el usuario navega a `/admin`
- **THEN** el sistema muestra cards de acceso a: Carreras, Cohortes, Materias, Usuarios, Panel de Auditoría, Log de Auditoría
- **THEN** cada card tiene un ícono, título y enlace a la ruta correspondiente
- **THEN** solo se muestran cards para las secciones que el usuario tiene permiso de ver

