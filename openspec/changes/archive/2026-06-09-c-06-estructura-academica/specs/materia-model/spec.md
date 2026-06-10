## ADDED Requirements

### Requirement: Materia ORM model

The system SHALL define a `Materia` SQLAlchemy model with the following columns:
- `id`: UUID primary key (via `TimeStampedMixin`)
- `tenant_id`: UUID FK → tenant.id, NOT NULL (via `TenantScopedMixin`)
- `codigo`: String(20), NOT NULL, unique per tenant (e.g., `"PROG_I"`, `"MAT_DIS"`)
- `nombre`: String(255), NOT NULL, full subject name (e.g., `"Programación I"`)
- `estado`: Enum(EstadoEntidad), NOT NULL, default `ACTIVA`
- `created_at`, `updated_at`, `deleted_at`: via `TimeStampedMixin`

The model SHALL have a `UniqueConstraint("tenant_id", "codigo")` for tenant-scoped uniqueness.

Materia is a **tenant-wide catalogue**: the same subject can be taught in multiple carreras and cohortes through the `Asignacion` entity (built in C-07).

#### Scenario: Create a materia
- **WHEN** a new `Materia` is created with valid `tenant_id`, `codigo`, `nombre`, `estado`
- **THEN** the record is persisted with auto-generated `id`, `created_at`, `updated_at`

#### Scenario: Materia codigo must be unique within a tenant
- **WHEN** attempting to create a second `Materia` with the same `codigo` in the same tenant
- **THEN** the database raises an integrity constraint violation

#### Scenario: Same codigo allowed in different tenants
- **WHEN** creating `Materia` with `codigo` that exists in a different tenant
- **THEN** the creation succeeds

#### Scenario: Materia default estado is ACTIVA
- **WHEN** a `Materia` is created without specifying `estado`
- **THEN** `estado` defaults to `ACTIVA`

### Requirement: MateriaRepository with tenant-scoped CRUD

The system SHALL provide a `MateriaRepository` extending `BaseRepository[Materia]` with:
- `create(data) -> Materia`
- `find_by_id(materia_id) -> Materia | None`
- `find_by_codigo(codigo) -> Materia | None`
- `get_all() -> list[Materia]`
- `update(materia) -> Materia`
- `soft_delete(materia_id) -> None`

All queries SHALL be scoped by tenant_id by default.

#### Scenario: Find materia by codigo
- **WHEN** calling `find_by_codigo("PROG_I")` in a tenant that has that materia
- **THEN** returns the matching materia

#### Scenario: Find materia by codigo returns None for wrong tenant
- **WHEN** calling `find_by_codigo("PROG_I")` and the codigo exists only in a different tenant
- **THEN** returns None

### Requirement: MateriaService with business logic

The system SHALL provide a `MateriaService` with at least:
- `listar() -> list[Materia]`
- `obtener(id) -> Materia`
- `crear(data: MateriaCreate) -> Materia` — validates uniqueness
- `actualizar(id, data: MateriaUpdate) -> Materia`
- `desactivar(id) -> Materia` — sets `estado = INACTIVA`

#### Scenario: Crear materia via service
- **WHEN** calling `crear()` with valid data
- **THEN** the service creates the materia and returns it

#### Scenario: Crear materia duplicate codigo
- **WHEN** calling `crear()` with an existing `codigo` in the same tenant
- **THEN** the service raises a `ValueError`

### Requirement: GET /api/v1/admin/materias — listar materias

#### Scenario: List all materias
- **WHEN** calling `GET /api/v1/admin/materias`
- **THEN** returns status 200 with a JSON array of materias

#### Scenario: Filter materias by estado
- **WHEN** calling `GET /api/v1/admin/materias?estado=ACTIVA`
- **THEN** returns only materias with `estado = "ACTIVA"`

### Requirement: POST /api/v1/admin/materias — crear materia

#### Scenario: Create materia successfully
- **WHEN** sending valid JSON `{"codigo": "PROG_I", "nombre": "Programación I"}`
- **THEN** returns status 201 with the created materia

#### Scenario: Create materia duplicate codigo
- **WHEN** sending a request with a `codigo` that already exists in the tenant
- **THEN** returns status 409 Conflict

### Requirement: GET /api/v1/admin/materias/{id} — obtener materia

#### Scenario: Get materia by id
- **WHEN** calling `GET /api/v1/admin/materias/{id}` with a valid id
- **THEN** returns status 200

### Requirement: PATCH /api/v1/admin/materias/{id} — actualizar materia

#### Scenario: Update materia nombre
- **WHEN** sending `{"nombre": "Nuevo nombre"}`
- **THEN** returns status 200 with the updated materia

### Requirement: DELETE /api/v1/admin/materias/{id} — desactivar materia

#### Scenario: Deactivate materia
- **WHEN** calling `DELETE /api/v1/admin/materias/{id}` on an active materia
- **THEN** returns status 200 with `estado = "INACTIVA"`
