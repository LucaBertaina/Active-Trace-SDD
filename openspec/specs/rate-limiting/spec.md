## ADDED Requirements

### Requirement: Login endpoint SHALL be rate-limited to 5 requests per 60 seconds per IP+email

The system SHALL apply rate limiting to `POST /api/auth/login` using slowapi middleware. The rate limit key SHALL be a composite of the client IP and the email from the request body. After 5 failed attempts within a 60-second sliding window, the endpoint SHALL return 429 Too Many Requests.

Rate limiting SHALL apply only to FAILED attempts (successful logins with valid credentials SHALL NOT consume the rate limit counter).

#### Scenario: Under rate limit returns normal response

- **WHEN** POST to `/api/auth/login` less than 5 times per 60 seconds with the same IP+email
- **THEN** responses are processed normally (200 or 401 depending on credentials)

#### Scenario: Exceeding rate limit returns 429

- **WHEN** POST to `/api/auth/login` 5 times within 60 seconds with the same IP+email, all failing
- **THEN** the 6th request returns status 429
- **AND** body indicates "Too Many Requests"
- **AND** response includes `Retry-After` header

#### Scenario: Rate limit is per IP+email composite key

- **WHEN** exceeding the rate limit with IP_A + email_X
- **THEN** requests with IP_A + email_Y are NOT affected
- **AND** requests with IP_B + email_X are NOT affected

#### Scenario: Rate limit resets after 60 seconds

- **WHEN** a rate limit has been exceeded for IP+email
- **THEN** after 60 seconds from the first failed attempt, the counter resets
- **AND** a new login attempt is processed normally

### Requirement: Rate limiting SHALL NOT apply to successful logins

The system SHALL track rate limiting only for FAILED login attempts. A successful login SHALL reset the counter for that IP+email.

#### Scenario: Successful login resets rate limit counter

- **WHEN** 4 failed login attempts for IP+email, then 1 successful login
- **THEN** the rate limit counter resets
- **AND** subsequent failed attempts start from 0 again

### Requirement: Rate limiting headers SHALL be included in responses

The system SHALL include standard rate limit headers in login responses:
- `X-RateLimit-Limit`: max requests per window (5)
- `X-RateLimit-Remaining`: remaining requests in current window
- `X-RateLimit-Reset`: Unix timestamp when the window resets

#### Scenario: Rate limit headers present in login response

- **WHEN** POST to `/api/auth/login`
- **THEN** the response includes `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` headers
