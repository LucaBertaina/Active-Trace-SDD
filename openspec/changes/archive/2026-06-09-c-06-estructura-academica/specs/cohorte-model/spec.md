## ADDED Requirements

### Requirement: Cohorte ORM model

The system SHALL define a `Cohorte` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `tenant_id`: UUID FK → tenant.id, NOT NULL (via `TenantScopedMixin`)
- `carrera_id`: UUID FK → carrera.id, NOT NULL
- `nombre`: String(50), NOT NULL, unique per tenant+carrera (e.g., `"AGO-2025"`, `"MAR-2026"`)
- `anio`: Integer, NOT NULL, start year
- `vig_desde`: Date, NOT NULL, start of validity
- `vig_hasta`: Date, nullable, end of validity (null = open cohort)
- `estado`: Enum(EstadoEntidad), NOT NULL, default `ACTIVA`
- `created_at`, `updated_at`, `deleted_at`: via `TimeStampedMixin`

The model SHALL have a `UniqueConstraint("tenant_id", "carrera_id", "nombre")` for tenant+carrer-scoped uniqueness.

#### Scenario: Create a cohorte
- **WHEN** a new `Cohorte` is created with valid `tenant_id`, `carrera_id`, `nombre`, `anio`, `vig_desde`, `estado`
- **THEN** the record is persisted with auto-generated `id`, `created_at`, `updated_at`

#### Scenario: Cohorte nombre must be unique per tenant and carrera
- **WHEN** attempting to create a second `Cohorte` with the same `nombre`, `tenant_id`, and `carrera_id`
- **THEN** the database raises an integrity constraint violation

#### Scenario: Same nombre allowed in different tenants or carreras
- **WHEN** creating `Cohorte` with `nombre` that exists under a different `carrera_id` or different tenant
- **THEN** the creation succeeds

#### Scenario: Cohorte vig_hasta can be null
- **WHEN** creating a `Cohorte` without `vig_hasta`
- **THEN** the record is created successfully with `vig_hasta = NULL`

#### Scenario: Cohorte requires an existing carrera
- **WHEN** creating a `Cohorte` with a `carrera_id` that does not exist
- **THEN** the database raises a foreign key constraint violation

### Requirement: CohorteRepository with tenant-scoped CRUD

The system SHALL provide a `CohorteRepository` extending `BaseRepository[Cohorte]` with:
- `create(data) -> Cohorte`
- `find_by_id(cohorte_id) -> Cohorte | None`
- `get_all() -> list[Cohorte]`
- `get_by_carrera(carrera_id) -> list[Cohorte]` — filter by carrera
- `update(cohorte) -> Cohorte`
- `soft_delete(cohorte_id) -> None`

All queries SHALL be scoped by tenant_id by default.

#### Scenario: Get cohortes by carrera
- **WHEN** calling `get_by_carrera(carrera_id)`
- **THEN** returns only cohortes for that carrera within the same tenant

#### Scenario: Tenant isolation for cohortes
- **WHEN** calling `get_all()` in Tenant A
- **THEN** returns only cohortes belonging to Tenant A

### Requirement: CohorteService with business logic

The system SHALL provide a `CohorteService` with at least:
- `listar(carrera_id: UUID | None = None) -> list[Cohorte]`
- `obtener(id) -> Cohorte`
- `crear(data: CohorteCreate) -> Cohorte` — validates carrera is active, validates uniqueness
- `actualizar(id, data: CohorteUpdate) -> Cohorte`
- `desactivar(id) -> Cohorte` — sets `estado = INACTIVA`

**Business rule**: A cohorte cannot be created or active if its parent carrera is `INACTIVA`.

#### Scenario: Crear cohorte with active carrera
- **WHEN** calling `crear()` with valid data for an active carrera
- **THEN** the service creates the cohorte via the repository

#### Scenario: Crear cohorte with inactive carrera raises error
- **WHEN** calling `crear()` for a carrera with `estado = INACTIVA`
- **THEN** the service raises a `ValueError` with message indicating carrera is inactive

#### Scenario: Desactivar cohorte
- **WHEN** calling `desactivar(id)` on an active cohorte
- **THEN** `estado` is set to `INACTIVA`

### Requirement: GET /api/v1/admin/cohortes — listar cohortes

The system SHALL provide `GET /api/v1/admin/cohortes` optionally filtered by `carrera_id`.

#### Scenario: List all cohortes
- **WHEN** calling `GET /api/v1/admin/cohortes`
- **THEN** returns status 200 with a JSON array of cohortes

#### Scenario: Filter cohortes by carrera
- **WHEN** calling `GET /api/v1/admin/cohortes?carrera_id=<uuid>`
- **THEN** returns only cohortes for that carrera

### Requirement: POST /api/v1/admin/cohortes — crear cohorte

The system SHALL provide `POST /api/v1/admin/cohortes` to create a new cohorte.

#### Scenario: Create cohorte successfully
- **WHEN** sending valid JSON with `carrera_id`, `nombre`, `anio`, `vig_desde`
- **THEN** returns status 201 with the created cohorte

#### Scenario: Create cohorte for inactive carrera
- **WHEN** sending a request with `carrera_id` that belongs to an inactive carrera
- **THEN** returns status 409 Conflict

### Requirement: GET /api/v1/admin/cohortes/{id} — obtener cohorte

#### Scenario: Get cohorte by id
- **WHEN** calling `GET /api/v1/admin/cohortes/{id}` with a valid id
- **THEN** returns status 200

### Requirement: PATCH /api/v1/admin/cohortes/{id} — actualizar cohorte

#### Scenario: Update cohorte nombre
- **WHEN** sending `{"nombre": "Nuevo nombre"}`
- **THEN** returns status 200 with the updated cohorte

### Requirement: DELETE /api/v1/admin/cohortes/{id} — desactivar cohorte

#### Scenario: Deactivate cohorte
- **WHEN** calling `DELETE /api/v1/admin/cohortes/{id}` on an active cohorte
- **THEN** returns status 200 with `estado = "INACTIVA"`
