## ADDED Requirements

### Requirement: Login page rendering

The system SHALL render a login page at `/login` with an email input, password input, and submit button.

#### Scenario: Login form display
- **WHEN** the user navigates to `/login`
- **THEN** the system SHALL display a form with `email` and `password` fields
- **AND** a "Iniciar Sesión" submit button

#### Scenario: Form validation
- **WHEN** the user submits the form with an invalid email format
- **THEN** the system SHALL display a validation error: "Email inválido"
- **AND** NOT submit the form

#### Scenario: Empty fields
- **WHEN** the user submits the form with empty fields
- **THEN** the system SHALL display validation errors for each empty required field
- **AND** NOT submit the form

---

### Requirement: Login API call

The system SHALL call `POST /api/v1/auth/login` with email and password upon form submission.

#### Scenario: Successful login
- **WHEN** the user submits valid credentials
- **THEN** the system SHALL call `POST /api/v1/auth/login` with `{ email, password }`
- **AND** receive `{ access_token, refresh_token, user }` in response
- **AND** store both tokens (access in memory + localStorage, refresh in localStorage)
- **AND** call `GET /api/v1/auth/session` to load user profile and permissions
- **AND** redirect to the default route based on user role

#### Scenario: Invalid credentials
- **WHEN** the API returns 401 with `detail: "invalid_credentials"`
- **THEN** the system SHALL display an error message: "Credenciales inválidas"
- **AND** stay on the login page

#### Scenario: Account locked
- **WHEN** the API returns 401 with `detail: "account_locked"`
- **THEN** the system SHALL display an error message: "Cuenta bloqueada. Contacte al administrador."
- **AND** stay on the login page

#### Scenario: 2FA required
- **WHEN** the API returns 401 with `detail: "2fa_required"`
- **THEN** the system SHALL store the temporary session token (if provided)
- **AND** redirect to `/auth/2fa` for second factor verification

#### Scenario: Server error
- **WHEN** the API returns a 5xx error
- **THEN** the system SHALL display a generic error message: "Error del servidor. Intente nuevamente."
- **AND** stay on the login page

---

### Requirement: Loading state

The system SHALL show a loading indicator while the login request is in progress.

#### Scenario: Loading indicator
- **WHEN** the user submits the form and the request is pending
- **THEN** the submit button SHALL show a spinner
- **AND** the form fields SHALL be disabled
- **AND** the text SHALL change to "Ingresando..."

#### Scenario: Loading ends
- **WHEN** the request completes (success or failure)
- **THEN** the loading indicator SHALL be removed
- **AND** the form SHALL be re-enabled

---

### Requirement: Redirect authenticated users

The system SHALL redirect already authenticated users away from the login page.

#### Scenario: Authenticated user visits login
- **WHEN** an authenticated user navigates to `/login`
- **THEN** the system SHALL redirect them to the default page based on their role

---

### Requirement: "Forgot password?" link

The system SHALL display a "¿Olvidaste tu contraseña?" link below the login form.

#### Scenario: Forgot password navigation
- **WHEN** the user clicks the "¿Olvidaste tu contraseña?" link
- **THEN** the system SHALL navigate to `/auth/forgot-password`
