## ADDED Requirements

### Requirement: Worker dispatch loop

The system SHALL implement a background dispatch loop `_communication_dispatch_loop()` that:

- Runs as an asyncio task within the existing `workers/main.py` TaskGroup.
- Runs on a configurable interval (default: every 10 seconds).
- Picks up eligible `Comunicacion` records in `Pendiente` state.
- A record is eligible if:
  - `estado = 'Pendiente'`
  - AND (`tenant.requiere_aprobacion_masiva = false` OR `comunicacion.aprobado_por IS NOT NULL`)
- Uses `SELECT ... FOR UPDATE SKIP LOCKED` to select records for processing.
- Batch size is configurable (default: 20 messages per cycle).
- For each message: decrypts `destinatario` → attempts send → updates `estado` accordingly.
- On success: sets `estado = 'Enviado'`, `enviado_at = now()`.
- On failure: sets `estado = 'Error'`, `error_msg = str(exception)`.
- Records stuck in `Enviando` for more than `DISPATCH_TIMEOUT_MINUTES` (default: 5) are automatically marked as `Error`.

#### Scenario: Worker picks up Pendiente messages

- **WHEN** there are 5 `Comunicacion` records in `Pendiente` state eligible for dispatch
- **WHEN** the worker dispatch loop runs
- **THEN** the worker SHALL transition each record to `Enviando`
- **THEN** after send attempt, each record SHALL be in `Enviado` or `Error` state
- **THEN** the worker SHALL process no more than `batch_size` records per cycle

#### Scenario: Worker respects FOR UPDATE SKIP LOCKED

- **WHEN** two worker instances run concurrently
- **WHEN** there are 10 pending messages and batch_size = 5
- **THEN** each instance SHALL process different records without locking conflicts

#### Scenario: Worker skips messages requiring approval

- **WHEN** a tenant has `requiere_aprobacion_masiva = true`
- **WHEN** a `Comunicacion` record for that tenant is in `Pendiente` with `aprobado_por = NULL`
- **THEN** the worker SHALL NOT pick up that record
- **WHEN** `aprobado_por` is set for that record
- **THEN** the worker SHALL pick it up on the next cycle

#### Scenario: Worker marks stuck Enviando as Error

- **WHEN** a message has been in `Enviando` for more than `DISPATCH_TIMEOUT_MINUTES`
- **THEN** the worker SHALL set `estado = 'Error'` and `error_msg = 'Timeout: stuck in Enviando'`

#### Scenario: Worker handles send failure gracefully

- **WHEN** the email sender raises an exception during send
- **THEN** the worker SHALL catch the exception
- **THEN** the message SHALL be set to `estado = 'Error'`
- **THEN** `error_msg` SHALL contain the exception message
- **THEN** the worker SHALL continue processing the remaining messages

#### Scenario: Worker logs progress

- **WHEN** the worker completes a dispatch cycle
- **THEN** the worker SHALL log: processed count, success count, error count

### Requirement: EmailSender abstraction

The system SHALL define an abstract `EmailSender` interface:

```python
class EmailSender(ABC):
    @abstractmethod
    async def send(self, *, destinatario: str, asunto: str, cuerpo: str) -> bool:
        ...
```

Two implementations SHALL be provided:

1. **MockEmailSender**: logs the message to the application log and returns `True`.
2. **SmtpEmailSender**: sends via SMTP using configured host, port, credentials, and TLS settings.

The SMTP implementation SHALL be activated when `SMTP_HOST` and `SMTP_PORT` settings are configured. Otherwise, the mock sender SHALL be used.

#### Scenario: Mock sender logs and returns success

- **WHEN** `MockEmailSender.send()` is called with valid parameters
- **THEN** the message SHALL be logged at INFO level
- **THEN** the method SHALL return `True`

#### Scenario: SMTP sender connects and sends

- **WHEN** `SmtpEmailSender` is configured with valid SMTP settings
- **WHEN** `send()` is called
- **THEN** the method SHALL connect to the SMTP server
- **THEN** the method SHALL send the email with correct FROM, TO, Subject, and Body
- **THEN** the method SHALL return `True`

### Requirement: Worker integration

The dispatch loop SHALL be integrated into `workers/main.py`:

- `_communication_dispatch_loop()` SHALL be created as a task in the `TaskGroup`.
- On `CancelledError` or `KeyboardInterrupt`, the loop SHALL log a shutdown message and exit cleanly.
- The loop SHALL recover from individual errors without crashing the entire worker.

#### Scenario: Dispatch loop starts with worker

- **WHEN** `workers/main.py` starts
- **THEN** the `TaskGroup` SHALL include the dispatch loop as a concurrent task
- **WHEN** the worker receives a shutdown signal
- **THEN** the dispatch loop SHALL log shutdown and exit gracefully
