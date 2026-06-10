# audit-helper Specification

## Purpose
Provides the `audit()` function and standardized action code constants for registering audit log entries across the system.

## Requirements

### Requirement: audit() function SHALL register an audit entry

The system SHALL provide an async function `audit()` in `app/services/audit_service.py` with the following signature:

```python
async def audit(
    *,
    accion: str,
    db: AsyncSession,
    actor_id: uuid.UUID,
    tenant_id: uuid.UUID,
    detalle: dict | None = None,
    filas_afectadas: int = 0,
    materia_id: uuid.UUID | None = None,
    impersonado_id: uuid.UUID | None = None,
    ip: str = "SYSTEM",
    user_agent: str | None = None,
) -> AuditLog:
    ...
```

The function SHALL:
1. Create an `AuditLog` instance with the provided parameters.
2. Persist it via `AuditLogRepository.create()`.
3. Return the created `AuditLog` instance.

#### Scenario: audit() creates a log entry successfully

- **WHEN** calling `audit(accion="CALIFICACIONES_IMPORTAR", db=session, actor_id=uuid, tenant_id=uuid, filas_afectadas=42)`
- **THEN** a new `AuditLog` record exists in the database
- **AND** the record has the correct `accion`, `actor_id`, `tenant_id`, and `filas_afectadas`

#### Scenario: audit() with detalle JSON

- **WHEN** calling `audit()` with `detalle={"curso": "matematicas", "archivo": "notas.xlsx"}`
- **THEN** the `detalle` column in the persisted record contains the exact JSON

#### Scenario: audit() with impersonado_id

- **WHEN** calling `audit()` with both `actor_id` and `impersonado_id` set
- **THEN** the record has both fields correctly stored

#### Scenario: audit() with materia_id

- **WHEN** calling `audit()` with `materia_id` set
- **THEN** the record preserves the materia context

### Requirement: Standardized action code constants SHALL be defined

The system SHALL define action code constants in `app/services/audit_service.py`:

```python
AUDIT_CALIFICACIONES_IMPORTAR = "CALIFICACIONES_IMPORTAR"
AUDIT_PADRON_CARGAR = "PADRON_CARGAR"
AUDIT_COMUNICACION_ENVIAR = "COMUNICACION_ENVIAR"
AUDIT_ASIGNACION_MODIFICAR = "ASIGNACION_MODIFICAR"
AUDIT_LIQUIDACION_CERRAR = "LIQUIDACION_CERRAR"
AUDIT_IMPERSONACION_INICIAR = "IMPERSONACION_INICIAR"
AUDIT_IMPERSONACION_FINALIZAR = "IMPERSONACION_FINALIZAR"
```

#### Scenario: Action code constants have correct values

- **WHEN** inspecting the audit action code constants
- **THEN** each constant has the expected string value matching the naming convention `MODULE_ACTION`
