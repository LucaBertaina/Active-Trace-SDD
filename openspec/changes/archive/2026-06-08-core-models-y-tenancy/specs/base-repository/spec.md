## ADDED Requirements

### Requirement: BaseRepository abstract class

The system SHALL provide an abstract `BaseRepository` generic class that:
- Accepts an `AsyncSession` and optional `tenant_id` in the constructor
- Uses a `TypeVar` bound to SQLAlchemy's `Base` declarative class
- Provides CRUD methods with tenant scope enforcement

#### Scenario: BaseRepository is instantiated with session

- **WHEN** a concrete repository inherits from `BaseRepository` and is instantiated with an `AsyncSession`
- **THEN** it is initialized and the `session` attribute is available

### Requirement: Tenant scope applied to all queries by default

Every read query SHALL filter by `tenant_id` by default. The `_apply_tenant_scope()` method SHALL be called in `get()`, `get_many()`, `update()`, `soft_delete()`.

#### Scenario: Query without tenant scope is not possible through public API

- **WHEN** a repository method (`get`, `get_many`, `soft_delete`) is called
- **THEN** the generated SQL includes a `WHERE tenant_id = :tenant_id` clause

#### Scenario: get excludes records from other tenants

- **WHEN** `get(id=some_id)` is called with a tenant_id of tenant A
- **THEN** it does NOT return a record that belongs to tenant B, even if the record with that id exists

### Requirement: get retrieves a single record by id

The `get(id, include_deleted=False)` method SHALL return a single entity by its UUID primary key, or `None` if not found. By default it excludes soft-deleted records.

#### Scenario: get finds existing record

- **WHEN** `get()` is called with the UUID of an existing active record
- **THEN** the record is returned

#### Scenario: get returns None for non-existent id

- **WHEN** `get()` is called with a UUID that does not exist
- **THEN** `None` is returned

#### Scenario: get excludes soft-deleted records by default

- **WHEN** `get()` is called with the UUID of a soft-deleted record
- **THEN** `None` is returned

#### Scenario: get includes soft-deleted records when requested

- **WHEN** `get(id, include_deleted=True)` is called with the UUID of a soft-deleted record
- **THEN** the record is returned (with non-null `deleted_at`)

### Requirement: get_many retrieves filtered records

The `get_many(filters, include_deleted, limit, offset)` method SHALL return a list of entities matching optional filter criteria, with pagination.

#### Scenario: get_many returns all active records

- **WHEN** `get_many()` is called without filters
- **THEN** a list of all active (non-deleted) records scoped to the tenant is returned

#### Scenario: get_many paginates results

- **WHEN** `get_many(limit=5, offset=0)` is called
- **THEN** at most 5 records are returned

#### Scenario: get_many filters by field value

- **WHEN** `get_many(filters={"is_active": True})` is called
- **THEN** only records where `is_active` is True are returned

### Requirement: create persists a new entity

The `create(entity)` method SHALL add an entity to the session and flush it to the database.

#### Scenario: create persists and returns entity

- **WHEN** `create()` is called with a new entity
- **THEN** the entity is added to the session, flushed, and returned with its generated fields

### Requirement: update persists modifications

The `update(entity)` method SHALL merge changes to an existing entity and flush to the database.

#### Scenario: update persists attribute changes

- **WHEN** an entity attribute is modified and `update()` is called
- **THEN** the changes are flushed to the database

### Requirement: soft_delete marks records as deleted

The `soft_delete(id)` method SHALL set `deleted_at` to the current timestamp on the record with the given UUID. It SHALL NOT remove the record from the database.

#### Scenario: soft_delete sets deleted_at

- **WHEN** `soft_delete(id)` is called on an active record
- **THEN** the record's `deleted_at` becomes non-null (a datetime with timezone)

#### Scenario: soft_delete on already deleted record is idempotent

- **WHEN** `soft_delete(id)` is called twice on the same record
- **THEN** the second call raises no error (is idempotent)

### Requirement: TenantRepository concrete implementation

The system SHALL provide a `TenantRepository` that inherits from `BaseRepository[Tenant]` with additional methods:
- `get_by_slug(slug: str) -> Tenant | None`
- `get_active() -> list[Tenant]`

#### Scenario: TenantRepository does not enforce tenant scope

- **WHEN** `TenantRepository` is instantiated
- **THEN** it does NOT apply tenant scope (tenant_id is None), since Tenant is the root entity

#### Scenario: get_by_slug finds tenant by slug

- **WHEN** `get_by_slug("utn-fra")` is called
- **THEN** the Tenant with `slug="utn-fra"` is returned, or `None` if not found

#### Scenario: get_active returns only active tenants

- **WHEN** `get_active()` is called
- **THEN** only tenants where `is_active=True` and `deleted_at IS NULL` are returned
