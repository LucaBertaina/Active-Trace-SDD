## ADDED Requirements

### Requirement: Centralized Axios instance

The system SHALL provide a single, centralized Axios instance configured with the API base URL.

#### Scenario: Axios instance creation
- **WHEN** the application initializes
- **THEN** an Axios instance SHALL be created with `baseURL` set from `VITE_API_BASE_URL` environment variable (default `http://localhost:8000/api/v1`)
- **AND** `withCredentials` SHALL be set to `false`

#### Scenario: Request timeout
- **WHEN** a request is made
- **THEN** the Axios instance SHALL have a timeout of 30 seconds

---

### Requirement: JWT auth interceptor

The system SHALL attach the JWT access token to every outgoing request via an Axios request interceptor.

#### Scenario: Authorization header
- **WHEN** a request is sent
- **THEN** the interceptor SHALL add an `Authorization: Bearer <access_token>` header if the token exists
- **AND** the interceptor SHALL NOT add the header if no token is available

#### Scenario: Excluded paths
- **WHEN** the request URL matches `/auth/login`, `/auth/refresh`, `/auth/forgot-password`, or `/auth/reset-password`
- **THEN** the interceptor SHALL NOT add the Authorization header
- **AND** the token SHALL NOT be required for these paths

---

### Requirement: Transparent token refresh

The system SHALL intercept 401 responses, attempt to refresh the access token, and retry the failed request transparently.

#### Scenario: Successful token refresh
- **WHEN** a request returns 401
- **THEN** the interceptor SHALL call `POST /api/v1/auth/refresh` with the stored refresh token
- **AND** on success, it SHALL retry the original failed request with the new access token
- **AND** it SHALL update both access and refresh tokens in memory and localStorage

#### Scenario: Concurrent 401 handling
- **WHEN** multiple requests fail with 401 simultaneously
- **THEN** only ONE refresh request SHALL be sent
- **AND** all pending requests SHALL wait for the refresh to complete
- **AND** they SHALL all be retried with the new token

#### Scenario: Refresh failure
- **WHEN** the refresh request itself returns 401
- **THEN** the interceptor SHALL clear all stored tokens
- **AND** redirect the user to `/login`

#### Scenario: Prevent refresh loop
- **WHEN** the original request is to `/auth/refresh` and it returns 401
- **THEN** the interceptor SHALL NOT attempt another refresh
- **AND** it SHALL clear tokens and redirect to `/login`

---

### Requirement: Typed API responses

The system SHALL provide typed request and response wrappers using TypeScript generics.

#### Scenario: Typed get request
- **WHEN** a GET request is made via the wrapper
- **THEN** the response data SHALL be typed with the specified generic parameter
- **AND** the wrapper SHALL extract `response.data` automatically

#### Scenario: Typed post request
- **WHEN** a POST request is made via the wrapper
- **THEN** the request body SHALL be typed
- **AND** the response data SHALL be typed

---

### Requirement: Error handling

The system SHALL provide a consistent error handling mechanism for API errors.

#### Scenario: API error parsing
- **WHEN** the API returns a 4xx or 5xx response
- **THEN** the error handler SHALL extract the `detail` field from the response body
- **AND** return a typed `ApiError` object with `status`, `message`, and optional `detail`

#### Scenario: Network error
- **WHEN** the request fails due to a network error
- **THEN** the error handler SHALL return an `ApiError` with status `0` and a generic "Network error" message

#### Scenario: 401 error passthrough
- **WHEN** a response returns 401
- **THEN** the interceptor SHALL NOT reject immediately
- **AND** it SHALL attempt token refresh before rejecting

#### Scenario: 403 error
- **WHEN** the API returns 403
- **THEN** the error handler SHALL preserve the status and message
- **AND** allow the calling code to handle the insufficient permissions error

---

### Requirement: Logout on 401 refresh failure

The system SHALL force logout and redirect to `/login` when token refresh fails.

#### Scenario: Forced logout
- **WHEN** the refresh token is invalid or expired
- **THEN** the interceptor SHALL clear `access_token` and `refresh_token` from both memory and localStorage
- **AND** redirect the browser to `/login`
