## ADDED Requirements

### Requirement: Forgot password request page

The system SHALL render a forgot password page at `/auth/forgot-password` with an email input and submit button.

#### Scenario: Forgot password form display
- **WHEN** the user navigates to `/auth/forgot-password`
- **THEN** the system SHALL display a form with an email field and "Enviar instrucciones" button
- **AND** display a message: "Ingrese su email y le enviaremos las instrucciones para restablecer su contraseña"

#### Scenario: Form validation
- **WHEN** the user submits with an invalid email format
- **THEN** the system SHALL display a validation error
- **AND** NOT submit the form

---

### Requirement: Send password reset request

The system SHALL call `POST /api/v1/auth/forgot-password` with the provided email.

#### Scenario: Successful request
- **WHEN** the user submits a valid email
- **THEN** the system SHALL call `POST /api/v1/auth/forgot-password` with `{ email }`
- **AND** display a success message: "Si el email está registrado, recibirá instrucciones en breve."
- **AND** show a link to return to login

#### Scenario: Server error
- **WHEN** the API returns an error
- **THEN** the system SHALL always display the same success message (do NOT reveal if email exists)
- **AND** show a link to return to login

---

### Requirement: Reset password page

The system SHALL render a reset password page at `/auth/reset-password` that accepts a token (from query parameter) and a new password.

#### Scenario: Reset form display
- **WHEN** the user navigates to `/auth/reset-password?token=xxx`
- **THEN** the system SHALL display a form with:
  - A new password field with strength requirements
  - A confirm password field
  - A "Restablecer contraseña" button
- **AND** the token SHALL be read from the query parameter

#### Scenario: Missing token
- **WHEN** the user navigates to `/auth/reset-password` without a token
- **THEN** the system SHALL display an error: "Enlace inválido o expirado."
- **AND** show a link to `/auth/forgot-password`

#### Scenario: Password validation
- **WHEN** the user submits a password shorter than 8 characters
- **THEN** the system SHALL display: "La contraseña debe tener al menos 8 caracteres"

#### Scenario: Password mismatch
- **WHEN** the user submits with different password and confirm password values
- **THEN** the system SHALL display: "Las contraseñas no coinciden"

---

### Requirement: Submit new password

The system SHALL call `POST /api/v1/auth/reset-password` with the token and new password.

#### Scenario: Successful reset
- **WHEN** the user submits a valid token and matching passwords
- **THEN** the system SHALL call `POST /api/v1/auth/reset-password` with `{ token, password }`
- **AND** display a success message: "Contraseña restablecida exitosamente."
- **AND** show a link to `/login`

#### Scenario: Invalid or expired token
- **WHEN** the API returns 400 with `detail: "invalid_token"`
- **THEN** the system SHALL display: "El enlace es inválido o ha expirado. Solicite uno nuevo."
- **AND** show a link to `/auth/forgot-password`
