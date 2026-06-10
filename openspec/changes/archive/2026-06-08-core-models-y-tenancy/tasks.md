## 1. Setup

- [x] 1.1 Add `cryptography` dependency to `backend/pyproject.toml` under `dependencies`
- [x] 1.2 Run `poetry lock` or `pip install -e .` to install the new dependency
- [x] 1.3 Verify import: `from cryptography.fernet import Fernet` works

## 2. Encryption utility (TDD)

- [x] 2.1 **RED**: Write test `test_encrypt_decrypt_roundtrip` — assert `decrypt_value(encrypt_value("texto")) == "texto"` — expect failure (function does not exist yet)
- [x] 2.2 **GREEN**: Implement `encrypt_value()` and `decrypt_value()` in `app/core/security.py` using `cryptography.fernet.Fernet` with `ENCRYPTION_KEY` from Settings (base64-encoded). Import Fernet from cryptography.
- [x] 2.3 **TRIANGULATE**: Write tests `test_encrypt_different_each_time`, `test_encrypt_empty_string`, `test_encrypt_unicode` — ensure all pass
- [x] 2.4 **RED**: Write test `test_decrypt_wrong_ciphertext` — expect `InvalidToken` on tampered ciphertext
- [x] 2.5 **GREEN/TRIANGULATE**: Ensure `decrypt_value` raises `InvalidToken` for invalid/tampered ciphertext — verify all encryption tests pass
- [x] 2.6 Verify no logging calls exist in the encryption module

## 3. Base Mixins (TDD)

- [x] 3.1 **RED**: Write test `test_mixin_has_uuid_id` — create a stub model inheriting `TimeStampedMixin`, assert `id` is a UUID on instantiation
- [x] 3.2 **GREEN**: Create `app/models/mixins.py` with `TimeStampedMixin` — `id` (UUID PK, default `uuid.uuid4()`), `created_at`, `updated_at`, `deleted_at`
- [x] 3.3 **TRIANGULATE**: Write test `test_timestamps_on_create` — persist a model inheriting `TimeStampedMixin`, assert `created_at` and `updated_at` are non-null timestamps with timezone
- [x] 3.4 **RED**: Write test `test_tenant_scoped_mixin_adds_tenant_id` — create a stub model inheriting both `TimeStampedMixin` and `TenantScopedMixin`, assert `tenant_id` column exists
- [x] 3.5 **GREEN**: Add `TenantScopedMixin` to `app/models/mixins.py` with `tenant_id` FK to `tenant.id`
- [x] 3.6 **TRIANGULATE**: Write test `test_tenant_model_has_no_tenant_id` — assert the `Tenant` model (from next task) does NOT have `tenant_id` column

## 4. Tenant Model (TDD)

- [x] 4.1 **RED**: Write test `test_tenant_creation` — create a `Tenant` with `name="UTN FRA"`, `slug="utn-fra"`, assert `id` is UUID, `name` and `slug` match
- [x] 4.2 **GREEN**: Create `app/models/tenant.py` with `Tenant` model — `__tablename__ = "tenant"`, inherits `Base` + `TimeStampedMixin`, has `name`, `slug` (unique), `settings` (JSONB), `is_active`
- [x] 4.3 **TRIANGULATE**: Write test `test_tenant_slug_unique` — create two tenants with same slug, assert `IntegrityError`
- [x] 4.4 Write test `test_tenant_settings_jsonb` — create tenant with custom settings dict, verify round-trip
- [x] 4.5 Update `app/models/__init__.py` to export `Tenant`, `TimeStampedMixin`, `TenantScopedMixin`

## 5. Base Repository (TDD)

- [x] 5.1 **RED**: Write test `test_repository_create_and_get` — instantiate `TenantRepository`, create a tenant, retrieve by `get(id)`, assert matches
- [x] 5.2 **GREEN**: Create `app/repositories/base.py` with `BaseRepository` — abstract generic class with session injection, `_apply_tenant_scope()`, `get()`, `get_many()`, `create()`, `update()`, `soft_delete()`
- [x] 5.3 **TRIANGULATE**: Write tests `test_get_returns_none_for_missing_id`, `test_get_many_pagination`, `test_create_flushes_entity`
- [x] 5.4 **RED**: Write test `test_soft_delete_sets_deleted_at` — create a record, soft delete, verify `deleted_at` is non-null
- [x] 5.5 **GREEN**: Implement `soft_delete()` in `BaseRepository` — sets `deleted_at = func.now()`, no hard delete
- [x] 5.6 **TRIANGULATE**: Write test `test_get_excludes_deleted_by_default` — soft delete a record, verify `get()` returns `None`
- [x] 5.7 Write test `test_get_includes_deleted_if_requested` — `get(id, include_deleted=True)` returns soft-deleted record
- [x] 5.8 Write test `test_soft_delete_idempotent` — calling `soft_delete()` twice on same record does not error

## 6. Tenant Repository (TDD)

- [x] 6.1 **RED**: Write test `test_tenant_repository_get_by_slug` — create tenant, retrieve by `get_by_slug`, assert matches
- [x] 6.2 **GREEN**: Create `app/repositories/tenant.py` with `TenantRepository(BaseRepository[Tenant])` — `get_by_slug()`, `get_active()`, with `tenant_id=None`
- [x] 6.3 **TRIANGULATE**: Write test `test_tenant_repository_get_active` — create active + inactive tenants, assert only active returned (and not deleted ones)
- [x] 6.4 Write test `test_tenant_repository_no_tenant_scope` — verify that `TenantRepository` does NOT apply tenant scope (no `tenant_id` filter)
- [x] 6.5 Update `app/repositories/__init__.py` to export `BaseRepository`, `TenantRepository`

## 7. Multi-tenant Isolation (TDD)

- [x] 7.1 **RED**: Write test `test_tenant_isolation_get` — create two tenants (A and B), create an entity scoped to A, assert `get()` with tenant A returns it, with tenant B returns `None`
- [x] 7.2 **GREEN**: Ensure `BaseRepository._apply_tenant_scope()` is called in `get()`, `get_many()`, `update()`, `soft_delete()` — use a concrete repository for a model that has `TenantScopedMixin` (create a temporary test model or use the TenantRepository patterns already in place)
- [x] 7.3 **TRIANGULATE**: Write test `test_tenant_isolation_get_many` — tenant B cannot see tenant A's records in `get_many()`
- [x] 7.4 Write test `test_tenant_isolation_soft_delete` — tenant B cannot soft-delete tenant A's records

## 8. Migration 001

- [x] 8.1 Create Alembic migration `001_create_tenant_table.py` with `op.create_table("tenant", ...)` including all columns, UUID PK, slug unique constraint, JSONB settings, boolean is_active, timestamps
- [x] 8.2 Run `alembic upgrade head` against test database — verify table exists via test query
- [x] 8.3 Run `alembic downgrade -1` — verify table is dropped
- [x] 8.4 Run `alembic upgrade head` again — verify table re-created
- [x] 8.5 Write test `test_migration_001_applies_and_rolls_back` — programmatically verify migration round-trip

## 9. Tenancy module and dependencies

- [x] 9.1 Implement `app/core/tenancy.py` — `TenantContext` class with `tenant_id`, `get_tenant()` function, `set_tenant()` function for testing
- [x] 9.2 Update `app/core/dependencies.py` — add `get_tenant()` FastAPI dependency that reads from tenancy module
- [x] 9.3 Write test `test_tenancy_context_set_and_get` — set a tenant_id, retrieve via `get_tenant()`, verify it matches

## 10. Final verification

- [x] 10.1 Run full test suite with `pytest tests/ -v` — verify all tests pass (52 passed, 1 skipped)
- [x] 10.2 Run `alembic check` — verify no unrecorded schema changes (No new upgrade operations detected)
- [x] 10.3 Run `alembic history` — verify migration 001 is present and current (`<base> -> b84649168dd6 (head), 001_create_tenant_table`)
