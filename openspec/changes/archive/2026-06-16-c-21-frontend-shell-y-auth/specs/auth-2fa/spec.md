## ADDED Requirements

### Requirement: 2FA verification page

The system SHALL render a 2FA verification page at `/auth/2fa` with a 6-digit code input and a verify button.

#### Scenario: 2FA form display
- **WHEN** the user is redirected to `/auth/2fa`
- **THEN** the system SHALL display a form with a 6-digit numeric input and a "Verificar" button
- **AND** display a message: "Ingrese el código de 6 dígitos de su aplicación autenticadora"

#### Scenario: Form validation
- **WHEN** the user submits with a non-numeric or incomplete code
- **THEN** the system SHALL display a validation error
- **AND** NOT submit the form

---

### Requirement: Verify TOTP code

The system SHALL call `POST /api/v1/auth/2fa/verify` with the TOTP code.

#### Scenario: Successful verification
- **WHEN** the user submits a valid TOTP code
- **THEN** the system SHALL call `POST /api/v1/auth/2fa/verify` with `{ code }`
- **AND** on success (`{ verified: true }`), SHALL complete the login flow (obtain tokens, redirect)

#### Scenario: Invalid code
- **WHEN** the API returns 400 with `detail: "invalid_code"`
- **THEN** the system SHALL display an error: "Código inválido. Intente nuevamente."
- **AND** stay on the 2FA page

#### Scenario: Expired code
- **WHEN** the API returns 400 with `detail: "expired_code"`
- **THEN** the system SHALL display an error: "Código expirado. Solicite un nuevo código."
- **AND** stay on the 2FA page

---

### Requirement: Back to login option

The system SHALL provide a way for the user to go back to the login page from the 2FA page.

#### Scenario: Back navigation
- **WHEN** the user clicks "Volver al inicio de sesión"
- **THEN** the system SHALL navigate to `/login`
- **AND** clear any temporary 2FA session data
