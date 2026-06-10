## ADDED Requirements

### Requirement: Fernet-based AES encryption utility

The system SHALL provide `encrypt_value(plain_text: str) -> str` and `decrypt_value(cipher_text: str) -> str` functions in `app.core.security` module, using `cryptography.fernet.Fernet` with the key from `Settings.ENCRYPTION_KEY`.

#### Scenario: encrypt_value returns encrypted string

- **WHEN** `encrypt_value("some plain text")` is called
- **THEN** the result is a non-empty string (base64-encoded Fernet token) different from the input

#### Scenario: decrypt_value reverses encrypt_value

- **WHEN** `decrypt_value(encrypt_value("some plain text"))` is called
- **THEN** the result is `"some plain text"`

#### Scenario: encrypt_value produces different output each call

- **WHEN** `encrypt_value("same text")` is called twice
- **THEN** the two ciphertext strings are different (Fernet uses random IV)

#### Scenario: decrypt_value with wrong key raises InvalidToken

- **WHEN** `decrypt_value` is called with a ciphertext produced by a different key
- **THEN** a `cryptography.fernet.InvalidToken` exception is raised

#### Scenario: decrypt_value with tampered ciphertext raises InvalidToken

- **WHEN** `decrypt_value` is called with a modified ciphertext string
- **THEN** a `cryptography.fernet.InvalidToken` exception is raised

#### Scenario: encrypt_value handles empty string

- **WHEN** `encrypt_value("")` is called
- **THEN** the result is a valid Fernet token that decrypts to `""`

#### Scenario: encrypt_value handles Unicode characters

- **WHEN** `encrypt_value("ñolë émojis 🎉")` is called
- **THEN** the ciphertext decrypts back to `"ñolë émojis 🎉"`

### Requirement: Encryption key from Settings

The `ENCRYPTION_KEY` SHALL be read from `Settings` (already validated to be exactly 32 characters). The key SHALL be base64-encoded before passing to Fernet (Fernet requires a 32-byte url-safe base64-encoded key).

#### Scenario: ENCRYPTION_KEY is converted to base64 for Fernet

- **WHEN** `encrypt_value` or `decrypt_value` is called
- **THEN** the `ENCRYPTION_KEY` from Settings is base64-urlsafe-encoded and used to initialize Fernet

### Requirement: Encrypted values never logged

The system SHALL ensure that encrypted values are never written to application logs. The encryption module itself SHALL NOT log any values it encrypts or decrypts.

#### Scenario: Encryption module does not log values

- **WHEN** a code review inspects the encryption module
- **THEN** there are no `logging` or `print` calls that output plaintext or ciphertext values
