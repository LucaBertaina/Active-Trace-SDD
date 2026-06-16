## ADDED Requirements

### Requirement: ProtectedRoute component

The system SHALL provide a `<ProtectedRoute>` component that redirects unauthenticated users to `/login`.

#### Scenario: Authenticated user
- **WHEN** an authenticated user accesses a protected route
- **THEN** the `<ProtectedRoute>` SHALL render the child routes
- **AND** NOT redirect

#### Scenario: Unauthenticated user
- **WHEN** an unauthenticated user accesses a protected route
- **THEN** the `<ProtectedRoute>` SHALL redirect to `/login`
- **AND** preserve the attempted URL in a query parameter (`?redirect=/original-path`)

#### Scenario: Loading state
- **WHEN** the authentication state is still loading
- **THEN** the `<ProtectedRoute>` SHALL render a full-page loading spinner
- **AND** NOT redirect or render children

---

### Requirement: PermissionRoute component

The system SHALL provide a `<PermissionRoute>` component that requires a specific permission to access the route.

#### Scenario: User has required permission
- **WHEN** the authenticated user has the required permission
- **THEN** the `<PermissionRoute>` SHALL render the child routes

#### Scenario: User lacks permission
- **WHEN** the authenticated user does NOT have the required permission
- **THEN** the `<PermissionRoute>` SHALL render a "403 - Sin permisos" page
- **AND** NOT redirect to login

#### Scenario: Unauthenticated user
- **WHEN** an unauthenticated user accesses a permission-protected route
- **THEN** the `<PermissionRoute>` SHALL redirect to `/login` (same as ProtectedRoute)

---

### Requirement: Post-login redirect

The system SHALL redirect the user to the originally requested URL after successful login.

#### Scenario: Redirect preserved
- **WHEN** an unauthenticated user was redirected to `/login?redirect=/dashboard`
- **AND** they successfully log in
- **THEN** the system SHALL redirect to `/dashboard`

#### Scenario: No redirect parameter
- **WHEN** the user logs in without a redirect parameter
- **THEN** the system SHALL redirect to the default route based on role

---

### Requirement: 404 page

The system SHALL render a "Not Found" page for any unmatched route.

#### Scenario: Unknown route
- **WHEN** the user navigates to a route that does not match any defined route
- **THEN** the system SHALL render a 404 page with:
  - "Página no encontrada" heading
  - A descriptive message
  - A link to return to the home page
