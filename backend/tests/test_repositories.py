"""Tests for app.repositories — BaseRepository CRUD, soft delete, multi-tenant isolation.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Tests that interact with the database use ``@pytest.mark.requires_db`` and
require a running PostgreSQL instance (see ``tests/conftest.py``).
"""

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


# ── Stub models for testing ──────────────────────────────────────────────

class RepoTestEntity(Base, TimeStampedMixin, TenantScopedMixin):
    """Stub entity with both mixins (has tenant_id) for repository tests."""
    __tablename__ = "_test_repo_entity"
    __table_args__ = {"extend_existing": True}
    name: Mapped[str] = mapped_column(String(100), nullable=False)


@pytest_asyncio.fixture(scope="module", autouse=True)
async def _ensure_repo_test_tables(test_engine):
    """Recreate test model tables if dropped by migration tests.

    Migration tests call ``_drop_all_tables()`` which drops ALL public tables,
    including ``_test_repo_entity``. This fixture recreates them so repository
    tests can use them. Idempotent — ``checkfirst=True`` skips existing tables.
    """
    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True)
        )
        await conn.commit()


# =====================================================================
# 5. Base Repository — CRUD
# =====================================================================

class TestBaseRepositoryCreateAndGet:
    """Suite: BaseRepository.get() and create() — happy path."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_create_and_get(self, test_session: AsyncSession):
        """GIVEN a TenantRepository
        WHEN a tenant is created and retrieved by get(id)
        THEN the returned entity matches the created one."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="UTN FRA", slug="utn-fra")
        created = await repo.create(tenant)

        assert created.id is not None
        assert created.name == "UTN FRA"
        assert created.slug == "utn-fra"

        retrieved = await repo.get(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.name == "UTN FRA"
        assert retrieved.slug == "utn-fra"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_returns_none_for_missing_id(self, test_session: AsyncSession):
        """GIVEN a TenantRepository
        WHEN get() is called with a non-existent UUID
        THEN None is returned."""
        from app.repositories.tenant import TenantRepository

        repo = TenantRepository(test_session)
        missing_id = uuid.uuid4()
        result = await repo.get(missing_id)
        assert result is None


class TestBaseRepositoryGetMany:
    """Suite: BaseRepository.get_many() — pagination and filtering."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_pagination(self, test_session: AsyncSession):
        """GIVEN multiple tenants exist
        WHEN get_many(limit=2, offset=0) is called
        THEN at most 2 records are returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        for i in range(5):
            t = Tenant(name=f"Tenant {i}", slug=f"tenant-{i}")
            await repo.create(t)

        results = await repo.get_many(limit=2, offset=0)
        assert len(results) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_all_active(self, test_session: AsyncSession):
        """GIVEN multiple tenants exist
        WHEN get_many() is called without filters
        THEN all tenants are returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        for i in range(3):
            t = Tenant(name=f"Tenant {i}", slug=f"tenant-{i}")
            await repo.create(t)

        results = await repo.get_many()
        assert len(results) == 3


class TestBaseRepositoryCreateFlush:
    """Suite: BaseRepository.create() — flush behaviour."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_flushes_entity(self, test_session: AsyncSession):
        """GIVEN a TenantRepository
        WHEN create() is called
        THEN the entity is flushed and receives generated fields (id, timestamps)."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Flush Test", slug="flush-test")
        created = await repo.create(tenant)

        assert created.id is not None
        assert created.created_at is not None
        assert created.updated_at is not None


class TestBaseRepositoryUpdate:
    """Suite: BaseRepository.update() — persist modifications."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_persists_changes(self, test_session: AsyncSession):
        """GIVEN a tenant exists
        WHEN its name is modified and update() is called
        THEN the change is persisted."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Original", slug="original")
        created = await repo.create(tenant)

        created.name = "Updated"
        updated = await repo.update(created)

        assert updated.name == "Updated"
        # Verify by re-fetching
        refetched = await repo.get(created.id)
        assert refetched is not None
        assert refetched.name == "Updated"


# =====================================================================
# 5. Base Repository — Soft Delete
# =====================================================================

class TestBaseRepositorySoftDelete:
    """Suite: BaseRepository.soft_delete() — marks records as deleted."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_sets_deleted_at(self, test_session: AsyncSession):
        """GIVEN an existing record
        WHEN soft_delete(id) is called
        THEN deleted_at becomes non-null."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="To Delete", slug="to-delete")
        created = await repo.create(tenant)

        await repo.soft_delete(created.id)

        # Fetch including deleted to verify
        deleted = await repo.get(created.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_excludes_deleted_by_default(self, test_session: AsyncSession):
        """GIVEN a soft-deleted record
        WHEN get() is called (default)
        THEN None is returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Hidden", slug="hidden")
        created = await repo.create(tenant)
        await repo.soft_delete(created.id)

        result = await repo.get(created.id)
        assert result is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_includes_deleted_if_requested(self, test_session: AsyncSession):
        """GIVEN a soft-deleted record
        WHEN get(id, include_deleted=True) is called
        THEN the record is returned with non-null deleted_at."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Visible-Deleted", slug="visible-deleted")
        created = await repo.create(tenant)
        await repo.soft_delete(created.id)

        result = await repo.get(created.id, include_deleted=True)
        assert result is not None
        assert result.deleted_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_idempotent(self, test_session: AsyncSession):
        """GIVEN an already soft-deleted record
        WHEN soft_delete() is called again
        THEN no error is raised (idempotent)."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Idempotent", slug="idempotent")
        created = await repo.create(tenant)

        await repo.soft_delete(created.id)  # First delete
        await repo.soft_delete(created.id)  # Second delete — should not error

        deleted = await repo.get(created.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None


# =====================================================================
# 6. Tenant Repository — specific queries
# =====================================================================

class TestTenantRepository:
    """Suite: TenantRepository-specific methods."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_get_by_slug(self, test_session: AsyncSession):
        """GIVEN a tenant exists with a specific slug
        WHEN get_by_slug(slug) is called
        THEN the matching tenant is returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="UTN FRA", slug="utn-fra")
        await repo.create(tenant)

        found = await repo.get_by_slug("utn-fra")
        assert found is not None
        assert found.name == "UTN FRA"
        assert found.slug == "utn-fra"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_get_by_slug_missing(self, test_session: AsyncSession):
        """GIVEN no tenant with the requested slug
        WHEN get_by_slug(slug) is called
        THEN None is returned."""
        from app.repositories.tenant import TenantRepository

        repo = TenantRepository(test_session)
        found = await repo.get_by_slug("non-existent")
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_get_active(self, test_session: AsyncSession):
        """GIVEN active and inactive tenants exist
        WHEN get_active() is called
        THEN only active (non-deleted) tenants are returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        active_a = Tenant(name="Active A", slug="active-a", is_active=True)
        active_b = Tenant(name="Active B", slug="active-b", is_active=True)
        inactive = Tenant(name="Inactive", slug="inactive", is_active=False)
        await repo.create(active_a)
        await repo.create(active_b)
        await repo.create(inactive)

        results = await repo.get_active()
        slugs = {t.slug for t in results}
        assert "active-a" in slugs
        assert "active-b" in slugs
        assert "inactive" not in slugs

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_get_active_excludes_deleted(self, test_session: AsyncSession):
        """GIVEN a deleted active tenant exists
        WHEN get_active() is called
        THEN the deleted tenant is not returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        repo = TenantRepository(test_session)
        tenant = Tenant(name="Active Then Deleted", slug="active-deleted", is_active=True)
        created = await repo.create(tenant)
        await repo.soft_delete(created.id)

        results = await repo.get_active()
        assert len(results) == 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_no_tenant_scope(self, test_session: AsyncSession):
        """GIVEN a TenantRepository
        WHEN _apply_tenant_scope is called
        THEN the query is returned unchanged (no tenant_id filter)."""
        from app.repositories.tenant import TenantRepository

        repo = TenantRepository(test_session)
        query = select(RepoTestEntity)  # type: ignore
        scoped = repo._apply_tenant_scope(query)
        assert scoped is query

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_repository_tenant_id_is_none(self, test_session: AsyncSession):
        """GIVEN a TenantRepository
        THEN its _tenant_id is None."""
        from app.repositories.tenant import TenantRepository

        repo = TenantRepository(test_session)
        assert repo._tenant_id is None


# =====================================================================
# 7. Multi-tenant Isolation
# =====================================================================

class TestMultiTenantIsolation:
    """Suite: Multi-tenant isolation — entities scoped to different tenants."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_isolation_get(self, test_session: AsyncSession):
        """GIVEN two tenants (A and B) and an entity scoped to tenant A
        WHEN get() is called with tenant A
        THEN the entity is returned
        WHEN get() is called with tenant B
        THEN None is returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(test_session)
        tenant_a = Tenant(name="Tenant A", slug="tenant-a")
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        await tenant_repo.create(tenant_a)
        await tenant_repo.create(tenant_b)

        # Create a concrete repository for RepoTestEntity scoped to tenant A
        repo_a = self._make_repo(test_session, tenant_a.id)
        entity = RepoTestEntity(name="Entity of A", tenant_id=tenant_a.id)
        entity.id = uuid.uuid4()
        created = await repo_a.create(entity)

        # Tenant A can see it
        from_a = await repo_a.get(created.id)
        assert from_a is not None
        assert from_a.name == "Entity of A"

        # Tenant B cannot see it
        repo_b = self._make_repo(test_session, tenant_b.id)
        from_b = await repo_b.get(created.id)
        assert from_b is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_isolation_get_many(self, test_session: AsyncSession):
        """GIVEN two tenants and entities scoped to each
        WHEN get_many() is called with tenant B
        THEN tenant B does NOT see tenant A's records."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(test_session)
        tenant_a = Tenant(name="Tenant A", slug="tenant-a")
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        await tenant_repo.create(tenant_a)
        await tenant_repo.create(tenant_b)

        # Create entity for tenant A and one for tenant B
        repo_a = self._make_repo(test_session, tenant_a.id)
        repo_b = self._make_repo(test_session, tenant_b.id)

        entity_a = RepoTestEntity(name="Entity of A", tenant_id=tenant_a.id)
        entity_a.id = uuid.uuid4()
        await repo_a.create(entity_a)

        entity_b = RepoTestEntity(name="Entity of B", tenant_id=tenant_b.id)
        entity_b.id = uuid.uuid4()
        await repo_b.create(entity_b)

        # Tenant B should only see its own
        results_b = await repo_b.get_many()
        names_b = {r.name for r in results_b}
        assert "Entity of B" in names_b
        assert "Entity of A" not in names_b

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_isolation_soft_delete(self, test_session: AsyncSession):
        """GIVEN an entity scoped to tenant A
        WHEN tenant B tries to soft_delete it
        THEN the entity is not affected (tenant B cannot see it)."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(test_session)
        tenant_a = Tenant(name="Tenant A", slug="tenant-a")
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        await tenant_repo.create(tenant_a)
        await tenant_repo.create(tenant_b)

        # Create entity for tenant A
        repo_a = self._make_repo(test_session, tenant_a.id)
        entity = RepoTestEntity(name="Entity of A", tenant_id=tenant_a.id)
        entity.id = uuid.uuid4()
        created = await repo_a.create(entity)

        # Tenant B tries to delete it
        repo_b = self._make_repo(test_session, tenant_b.id)
        await repo_b.soft_delete(created.id)

        # Entity should still be visible to tenant A (not soft-deleted by B)
        from_a = await repo_a.get(created.id, include_deleted=True)
        assert from_a is not None
        assert from_a.deleted_at is None, "Tenant B should not be able to soft-delete tenant A's record"

    def _make_repo(self, session: AsyncSession, tenant_id: uuid.UUID):
        return _make_concrete_repo(session, tenant_id)


def _make_concrete_repo(session: AsyncSession, tenant_id: uuid.UUID):
    """Create a concrete repository for RepoTestEntity scoped to a tenant."""
    from app.repositories.base import BaseRepository

    class _ConcreteRepo(BaseRepository[RepoTestEntity]):  # type: ignore
        @property
        def _model(self):
            return RepoTestEntity

    return _ConcreteRepo(session, tenant_id=tenant_id)


# =====================================================================
# 7. Multi-tenant Isolation — scope applied in update
# =====================================================================

class TestMultiTenantIsolationUpdate:
    """Suite: Multi-tenant isolation on update()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_isolation_update_other_fails(self, test_session: AsyncSession):
        """GIVEN an entity scoped to tenant A
        WHEN tenant B tries to update it
        THEN tenant B cannot access it (get returns None)."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(test_session)
        tenant_a = Tenant(name="Tenant A", slug="tenant-a")
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        await tenant_repo.create(tenant_a)
        await tenant_repo.create(tenant_b)

        repo_a = _make_concrete_repo(test_session, tenant_a.id)
        entity = RepoTestEntity(name="Entity of A", tenant_id=tenant_a.id)
        entity.id = uuid.uuid4()
        created = await repo_a.create(entity)

        # Tenant B tries to fetch and update
        repo_b = _make_concrete_repo(test_session, tenant_b.id)
        from_b = await repo_b.get(created.id)
        assert from_b is None, "Tenant B should not see tenant A's entity"
