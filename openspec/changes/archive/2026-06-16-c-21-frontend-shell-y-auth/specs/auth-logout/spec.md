## ADDED Requirements

### Requirement: Logout button in layout

The system SHALL display a logout button in the header area of the authenticated layout.

#### Scenario: Logout button visibility
- **WHEN** the user is authenticated
- **THEN** a logout button SHALL be visible in the header
- **AND** it SHALL display the text "Cerrar sesión" or an icon with the tooltip

#### Scenario: Logout button hidden when unauthenticated
- **WHEN** the user is NOT authenticated
- **THEN** the logout button SHALL NOT be rendered

---

### Requirement: Logout API call

The system SHALL call `POST /api/v1/auth/logout` when the user clicks the logout button.

#### Scenario: Successful logout
- **WHEN** the user clicks "Cerrar sesión"
- **THEN** the system SHALL call `POST /api/v1/auth/logout`
- **AND** clear `access_token` and `refresh_token` from memory and localStorage
- **AND** clear the AuthContext state
- **AND** redirect to `/login`

#### Scenario: Logout API failure
- **WHEN** the API returns an error (4xx or 5xx)
- **THEN** the system SHALL still clear local tokens and session state
- **AND** redirect to `/login`
- **AND** NOT show any error to the user

#### Scenario: Logout loading state
- **WHEN** the logout request is in progress
- **THEN** the logout button SHALL show a loading state and be disabled
