## ADDED Requirements

### Requirement: MoodleClient class
The system SHALL provide a `MoodleClient` class in `integrations/moodle_ws.py` that encapsulates communication with a Moodle instance via its Web Services API.

#### Scenario: Client initializes with tenant credentials
- **WHEN** a `MoodleClient` is instantiated with a `tenant_id`
- **THEN** the client SHALL read `MOODLE_WS_URL` and `MOODLE_WS_TOKEN` for that tenant from configuration
- **AND** raise `MoodleWSConfigError` if either value is missing or empty

#### Scenario: Client calls wsfunction
- **WHEN** the client calls `_call("core_enrol_get_enrolled_users", {"courseid": 42})`
- **THEN** it SHALL send an HTTP POST to `{MOODLE_WS_URL}/webservice/rest/server.php` with params `wstoken`, `wsfunction`, `moodlewsrestformat=json`, and the function-specific params
- **AND** return the parsed JSON response

#### Scenario: Client raises MoodleWSRetry on timeout
- **WHEN** the HTTP request to Moodle times out or raises `ConnectionError`
- **THEN** the client SHALL raise `MoodleWSRetry`

#### Scenario: Client raises MoodleWSAuth on 4xx
- **WHEN** Moodle responds with HTTP 401 or 403
- **THEN** the client SHALL raise `MoodleWSAuth`

#### Scenario: Client raises MoodleWSError on 5xx
- **WHEN** Moodle responds with HTTP 500 or 502
- **THEN** the client SHALL raise `MoodleWSError`

#### Scenario: Client handles Moodle fault in response body
- **WHEN** Moodle responds with HTTP 200 but body contains `{"exception": ...}`
- **THEN** the client SHALL raise `MoodleWSFault`

### Requirement: Moodle function wrappers
The `MoodleClient` SHALL provide typed wrapper methods for core Moodle WS functions.

#### Scenario: get_enrolled_users returns list
- **WHEN** calling `client.get_enrolled_users(course_id=42)`
- **THEN** the method SHALL call `core_enrol_get_enrolled_users` with `courseid=42`
- **AND** return a list of dicts with keys: `id`, `fullname`, `email`, `roles`

#### Scenario: get_users supports criteria
- **WHEN** calling `client.get_users(criteria=[{"key": "email", "value": "test@example.com"}])`
- **THEN** the method SHALL call `core_user_get_users` with the criteria
- **AND** return a list of matching user dicts

#### Scenario: get_grades returns grade items
- **WHEN** calling `client.get_grades(course_id=42, user_ids=[1, 2, 3])`
- **THEN** the method SHALL call `core_grades_get_grades` with `courseid=42` and `userids=[1,2,3]`
- **AND** return a list of grade item dicts (reserved for C-10)

### Requirement: Error types hierarchy
The system SHALL define a hierarchy of Moodle WS exceptions in `integrations/moodle_ws.py`.

#### Scenario: Exception hierarchy
- **WHEN** any Moodle WS error occurs
- **THEN** the system SHALL raise one of:
  - `MoodleWSConfigError` (configuration missing)
  - `MoodleWSRetry` (transient network error)
  - `MoodleWSAuth` (authentication failure)
  - `MoodleWSError` (server error)
  - `MoodleWSFault` (Moodle API fault)
  - All inherit from a common `MoodleWSError` base

### Requirement: Retry with backoff
The client SHALL support automatic retry with exponential backoff for transient errors.

#### Scenario: Retry on MoodleWSRetry
- **WHEN** a call raises `MoodleWSRetry`
- **THEN** the caller SHALL retry up to 3 times with backoff: 1s, 4s, 16s
- **AND** if all retries fail, propagate the last exception
