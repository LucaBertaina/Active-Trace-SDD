## ADDED Requirements

### Requirement: Carrera ORM model

The system SHALL define a `Carrera` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `tenant_id`: UUID FK → tenant.id, NOT NULL (via `TenantScopedMixin`)
- `codigo`: String(20), NOT NULL, unique per tenant (e.g., `"TUPAD"`, `"LIC_SE"`)
- `nombre`: String(255), NOT NULL, full program name
- `estado`: Enum(EstadoEntidad), NOT NULL, default `ACTIVA`
- `created_at`, `updated_at`, `deleted_at`: via `TimeStampedMixin`

The model SHALL have a `UniqueConstraint("tenant_id", "codigo")` for tenant-scoped uniqueness.

The `estado` field SHALL use a shared `EstadoEntidad` enum with values `ACTIVA` and `INACTIVA`.

#### Scenario: Create a carrera
- **WHEN** a new `Carrera` is created with valid `tenant_id`, `codigo`, `nombre`, `estado`
- **THEN** the record is persisted with auto-generated `id`, `created_at`, `updated_at`

#### Scenario: Carrera codigo must be unique within a tenant
- **WHEN** attempting to create a second `Carrera` with the same `codigo` in the same tenant
- **THEN** the database raises an integrity constraint violation

#### Scenario: Same codigo allowed in different tenants
- **WHEN** creating `Carrera` with `codigo` that exists in a different tenant
- **THEN** the creation succeeds (uniqueness is scoped per tenant)

#### Scenario: Carrera default estado is ACTIVA
- **WHEN** a `Carrera` is created without specifying `estado`
- **THEN** `estado` defaults to `ACTIVA`

### Requirement: CarreraRepository with tenant-scoped CRUD

The system SHALL provide a `CarreraRepository` extending `BaseRepository[Carrera]` with at least:
- `create(data) -> Carrera` — validates tenant scope
- `find_by_id(carrera_id) -> Carrera | None` — tenant-scoped
- `get_all() -> list[Carrera]` — tenant-scoped, excludes soft-deleted
- `update(carrera) -> Carrera` — validates tenant scope
- `soft_delete(carrera_id) -> None` — sets `deleted_at`

#### Scenario: Find carrera by id within tenant
- **WHEN** calling `find_by_id(id)` with an existing carrera id
- **THEN** returns the carrera if it belongs to the same tenant
- **AND** returns `None` if the carrera belongs to a different tenant (tenant isolation)

#### Scenario: Get all carreras returns only tenant's records
- **WHEN** calling `get_all()` in Tenant A
- **THEN** returns only carreras belonging to Tenant A, not Tenant B

### Requirement: CarreraService with business logic

The system SHALL provide a `CarreraService` with at least:
- `listar() -> list[Carrera]`
- `obtener(id) -> Carrera` — raises `HTTPException(404)` if not found
- `crear(data: CarreraCreate) -> Carrera` — validates uniqueness, sets defaults
- `actualizar(id, data: CarreraUpdate) -> Carrera` — partial update
- `desactivar(id) -> Carrera` — sets `estado = INACTIVA`

#### Scenario: Crear carrera via service
- **WHEN** calling `crear()` with valid data
- **THEN** the service creates the carrera via the repository and returns it

#### Scenario: Crear carrera duplicate codigo raises error
- **WHEN** calling `crear()` with an existing `codigo` in the same tenant
- **THEN** the service raises a `ValueError` or domain-specific exception

#### Scenario: Desactivar carrera sets estado to INACTIVA
- **WHEN** calling `desactivar(id)` on an active carrera
- **THEN** `estado` is set to `INACTIVA` and the record is returned

#### Scenario: Obtener carrera returns 404 if not found
- **WHEN** calling `obtener(id)` with a non-existent id
- **THEN** the service raises an `HTTPException(404)`

### Requirement: GET /api/v1/admin/carreras — listar carreras

The system SHALL provide `GET /api/v1/admin/carreras` that returns all carreras for the active tenant.

#### Scenario: List all carreras
- **WHEN** an authenticated user with `estructura:gestionar` calls `GET /api/v1/admin/carreras`
- **THEN** the response SHALL return a JSON array with all carreras (id, codigo, nombre, estado, created_at, updated_at)
- **THEN** the response SHALL have status 200

### Requirement: POST /api/v1/admin/carreras — crear carrera

The system SHALL provide `POST /api/v1/admin/carreras` to create a new carrera.

#### Scenario: Create carrera successfully
- **WHEN** sending valid JSON body `{"codigo": "TUPAD", "nombre": "Tecnicatura Universitaria en Programación y Administración de Datos"}`
- **THEN** the response SHALL return status 201 and the created carrera with its generated id

#### Scenario: Create carrera with duplicate codigo
- **WHEN** sending a request with a `codigo` that already exists in the tenant
- **THEN** the response SHALL return status 409 Conflict

### Requirement: GET /api/v1/admin/carreras/{id} — obtener carrera

The system SHALL provide `GET /api/v1/admin/carreras/{id}` to retrieve a single carrera.

#### Scenario: Get carrera by id
- **WHEN** calling `GET /api/v1/admin/carreras/{id}` with a valid id
- **THEN** the response SHALL return status 200 with the carrera data

#### Scenario: Get carrera returns 404
- **WHEN** calling `GET /api/v1/admin/carreras/{id}` with a non-existent id
- **THEN** the response SHALL return status 404

### Requirement: PATCH /api/v1/admin/carreras/{id} — actualizar carrera

The system SHALL provide `PATCH /api/v1/admin/carreras/{id}` for partial updates.

#### Scenario: Update carrera nombre
- **WHEN** sending `{"nombre": "Nuevo nombre"}`
- **THEN** the response SHALL return status 200 with the updated carrera

### Requirement: DELETE /api/v1/admin/carreras/{id} — desactivar carrera

The system SHALL provide `DELETE /api/v1/admin/carreras/{id}` to deactivate a carrera.
This SHALL set `estado = INACTIVA`, NOT physically delete the record.

#### Scenario: Deactivate carrera
- **WHEN** calling `DELETE /api/v1/admin/carreras/{id}` on an active carrera with no active cohorts
- **THEN** the response SHALL return status 200 with `estado = "INACTIVA"`

#### Scenario: Deactivate carrera with active cohorts
- **WHEN** calling `DELETE /api/v1/admin/carreras/{id}` on a carrera that has active cohorts
- **THEN** the response SHALL return status 409 Conflict
