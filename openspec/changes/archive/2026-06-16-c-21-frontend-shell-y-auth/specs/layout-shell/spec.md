## ADDED Requirements

### Requirement: Authenticated layout

The system SHALL provide an `<AppLayout>` component that wraps authenticated pages with header, sidebar, and content area.

#### Scenario: Layout structure
- **WHEN** the user is authenticated and navigates within the app
- **THEN** the layout SHALL render:
  - A **Header** at the top with: logo/brand, user info (name + role), and logout button
  - A **Sidebar** on the left with navigation menu
  - A **Main Content Area** that renders the active route via `<Outlet />`
  - A **Footer** minimal with version info

#### Scenario: Mobile responsiveness
- **WHEN** the viewport is less than 768px wide
- **THEN** the sidebar SHALL be hidden by default
- **AND** a hamburger button SHALL toggle the sidebar as an overlay

---

### Requirement: Dynamic sidebar menu

The sidebar SHALL dynamically build navigation items based on the user's permissions.

#### Scenario: Menu items by permissions
- **WHEN** the user has permissions for a module
- **THEN** a corresponding menu item SHALL appear in the sidebar
- **AND** menu items SHALL be grouped by functional area

#### Scenario: No permission for module
- **WHEN** the user does NOT have any permission for a module
- **THEN** that module SHALL NOT appear in the sidebar

#### Scenario: Active route highlighting
- **WHEN** a menu item corresponds to the current active route
- **THEN** that menu item SHALL be visually highlighted

#### Scenario: Icons
- **WHEN** a menu item is displayed
- **THEN** it SHALL include an icon (from lucide-react) and a label

---

### Requirement: Sidebar collapsible

The sidebar SHALL be collapsible via a toggle button.

#### Scenario: Collapse sidebar
- **WHEN** the user clicks the collapse toggle
- **THEN** the sidebar SHALL collapse to show only icons
- **AND** the main content area SHALL expand to fill the space

#### Scenario: Expand sidebar
- **WHEN** the user clicks the expand toggle while collapsed
- **THEN** the sidebar SHALL expand to show icons and labels

#### Scenario: Persist preference
- **WHEN** the user toggles the sidebar
- **THEN** the collapsed/expanded state SHALL be persisted in localStorage

---

### Requirement: User info in header

The header SHALL display the current user's name, role, and an avatar (or initials fallback).

#### Scenario: Display user info
- **WHEN** the user is authenticated
- **THEN** the header SHALL show:
  - User's full name
  - User's primary role (display name)
  - Initials avatar (first letter of first name + first letter of last name)

#### Scenario: User dropdown
- **WHEN** the user clicks on their name/avatar
- **THEN** a dropdown SHALL appear with options: "Mi Perfil" (placeholder, links to `/perfil`), "Cerrar sesión"
