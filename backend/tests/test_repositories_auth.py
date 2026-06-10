"""Tests for auth-related repositories — User, RefreshToken, RecoveryToken.

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
All DB-interacting tests use ``@pytest.mark.requires_db``.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

# Import models at module level so they register with Base.metadata
# before the session-scoped ddl_setup fixture runs.
from app.core.security import hash_email
from app.models.recovery_token import RecoveryToken  # noqa: F401 — registers table
from app.models.refresh_token import RefreshToken  # noqa: F401 — registers table
from app.models.tenant import Tenant  # noqa: F401 — registers table
from app.models.user import User  # noqa: F401 — registers table


# ══════════════════════════════════════════════════════════════════════════════
# 5.1 RED — UserRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestUserRepository:
    """Suite: UserRepository — create, find_by_email, find_by_id, soft_delete."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_user(self, test_session: AsyncSession):
        """GIVEN a UserRepository
        WHEN a User is created
        THEN it has an id and the fields match."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-ur-create")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        user = User(
            tenant_id=tenant.id,
            email="create@test.com",
            email_hash=hash_email("create@test.com"),
            password_hash="$argon2id$hash123",
            nombre="Create",
            apellidos="User",
        )
        created = await repo.create(user)

        assert created.id is not None
        assert created.email == "create@test.com"
        assert created.nombre == "Create"
        assert created.apellidos == "User"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_email_found(self, test_session: AsyncSession):
        """GIVEN a user exists
        WHEN find_by_email is called with the correct email
        THEN the user is returned."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-ur-email")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        user = User(
            tenant_id=tenant.id,
            email="findme@test.com",
            email_hash=hash_email("findme@test.com"),
            password_hash="$argon2id$hash",
            nombre="Find",
            apellidos="Me",
        )
        await repo.create(user)

        found = await repo.find_by_email(tenant.id, "findme@test.com")
        assert found is not None
        assert found.id == user.id
        assert found.email == "findme@test.com"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_email_not_found(self, test_session: AsyncSession):
        """GIVEN no user with the given email
        WHEN find_by_email is called
        THEN None is returned."""
        from app.models.tenant import Tenant

        tenant = Tenant(name="Test", slug="test-ur-email-nf")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        found = await repo.find_by_email(tenant.id, "nobody@test.com")
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_email_uses_email_hash(self, test_session: AsyncSession):
        """GIVEN a user exists
        WHEN find_by_email is called with different case
        THEN the user is still found (hash_email lowercases)."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-ur-case")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        user = User(
            tenant_id=tenant.id,
            email="Case@Test.com",
            email_hash=hash_email("Case@Test.com"),
            password_hash="$argon2id$hash",
            nombre="Case",
            apellidos="Test",
        )
        await repo.create(user)

        # Search with different case — should still match via email_hash
        found = await repo.find_by_email(tenant.id, "case@test.com")
        assert found is not None
        assert found.id == user.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_email_tenant_isolation(self, test_session: AsyncSession):
        """GIVEN the same email in two different tenants
        WHEN find_by_email is called for each tenant separately
        THEN each tenant sees only its own user."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant_a = Tenant(name="Tenant A", slug="test-ur-iso-a")
        tenant_b = Tenant(name="Tenant B", slug="test-ur-iso-b")
        test_session.add_all([tenant_a, tenant_b])
        await test_session.flush()

        email = "same@test.com"
        repo_a = self._make_user_repo(test_session, tenant_a.id)
        repo_b = self._make_user_repo(test_session, tenant_b.id)

        user_a = User(
            tenant_id=tenant_a.id, email=email,
            email_hash=hash_email(email), password_hash="hash",
            nombre="A", apellidos="User",
        )
        user_b = User(
            tenant_id=tenant_b.id, email=email,
            email_hash=hash_email(email), password_hash="hash",
            nombre="B", apellidos="User",
        )
        await repo_a.create(user_a)
        await repo_b.create(user_b)

        # Search within tenant A — finds user A, same email_hash but different tenant
        found_a = await repo_a.find_by_email(tenant_a.id, email)
        assert found_a is not None
        assert found_a.nombre == "A"
        assert found_a.tenant_id == tenant_a.id

        # Search within tenant B — finds user B
        found_b = await repo_b.find_by_email(tenant_b.id, email)
        assert found_b is not None
        assert found_b.nombre == "B"
        assert found_b.tenant_id == tenant_b.id

        # Both have the same email_hash (same email, different tenants)
        assert found_a.email_hash == found_b.email_hash
        assert found_a.id != found_b.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_id_found(self, test_session: AsyncSession):
        """GIVEN a user exists
        WHEN find_by_id is called with the user's id
        THEN the user is returned."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-ur-fid")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        user = User(
            tenant_id=tenant.id, email="byid@test.com",
            email_hash=hash_email("byid@test.com"), password_hash="hash",
            nombre="By", apellidos="Id",
        )
        created = await repo.create(user)

        found = await repo.find_by_id(created.id)
        assert found is not None
        assert found.id == created.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_id_not_found(self, test_session: AsyncSession):
        """GIVEN no user with the given id
        WHEN find_by_id is called
        THEN None is returned."""
        from app.models.tenant import Tenant

        tenant = Tenant(name="Test", slug="test-ur-fid-nf")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        found = await repo.find_by_id(uuid.uuid4())
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_user(self, test_session: AsyncSession):
        """GIVEN a user exists
        WHEN soft_delete is called
        THEN deleted_at is set and the user is excluded from normal queries."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-ur-sd")
        test_session.add(tenant)
        await test_session.flush()

        repo = self._make_user_repo(test_session, tenant.id)
        user = User(
            tenant_id=tenant.id, email="sd@test.com",
            email_hash=hash_email("sd@test.com"), password_hash="hash",
            nombre="Soft", apellidos="Delete",
        )
        created = await repo.create(user)

        await repo.soft_delete(created.id)

        # Should not be found by default
        assert await repo.find_by_id(created.id) is None
        # Should be found with include_deleted
        deleted = await repo.get(created.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None

    def _make_user_repo(self, session: AsyncSession, tenant_id: uuid.UUID):
        from app.repositories.user_repository import UserRepository
        return UserRepository(session, tenant_id=tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# 5.3 RED — RefreshTokenRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestRefreshTokenRepository:
    """Suite: RefreshTokenRepository — create, find_by_jti, mark_used, revoke_all."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_refresh_token(self, test_session: AsyncSession):
        """GIVEN a RefreshTokenRepository
        WHEN a RefreshToken is created
        THEN it has id, jti, user_id, expires_at, and used_at is None."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        jti = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        rt = await repo.create(
            jti=jti, user_id=user.id, expires_at=expires_at,
        )

        assert rt.id is not None
        assert rt.jti == jti
        assert rt.user_id == user.id
        assert rt.expires_at is not None
        assert rt.used_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_jti_found(self, test_session: AsyncSession):
        """GIVEN a refresh token exists
        WHEN find_by_jti is called with its jti
        THEN the token is returned."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        jti = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        created = await repo.create(jti=jti, user_id=user.id, expires_at=expires_at)

        found = await repo.find_by_jti(jti)
        assert found is not None
        assert found.id == created.id
        assert found.jti == jti

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_jti_not_found(self, test_session: AsyncSession):
        """GIVEN no refresh token with the given jti
        WHEN find_by_jti is called
        THEN None is returned."""
        repo = self._make_repo(test_session)
        found = await repo.find_by_jti("non-existent-jti")
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_mark_used(self, test_session: AsyncSession):
        """GIVEN a refresh token exists
        WHEN mark_used is called
        THEN used_at is set."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        jti = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        await repo.create(jti=jti, user_id=user.id, expires_at=expires_at)

        await repo.mark_used(jti)
        found = await repo.find_by_jti(jti)
        assert found is not None
        assert found.used_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_revoke_all_for_user(self, test_session: AsyncSession):
        """GIVEN multiple refresh tokens for the same user
        WHEN revoke_all_for_user is called
        THEN all tokens for that user have used_at set."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        jti_1 = str(uuid.uuid4())
        jti_2 = str(uuid.uuid4())
        await repo.create(jti=jti_1, user_id=user.id, expires_at=expires_at)
        await repo.create(jti=jti_2, user_id=user.id, expires_at=expires_at)

        await repo.revoke_all_for_user(user.id)

        assert (await repo.find_by_jti(jti_1)).used_at is not None
        assert (await repo.find_by_jti(jti_2)).used_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_revoke_all_does_not_affect_other_users(self, test_session: AsyncSession):
        """GIVEN refresh tokens for two different users
        WHEN revoke_all_for_user is called for user A
        THEN user B's tokens are NOT revoked."""
        tenant, user_a = await self._seed_user(test_session)
        # Create a second user in same tenant
        from app.models.user import User

        user_b = User(
            tenant_id=tenant.id, email="other@test.com",
            email_hash=hash_email("other@test.com"), password_hash="hash",
            nombre="Other", apellidos="User",
        )
        test_session.add(user_b)
        await test_session.flush()

        repo = self._make_repo(test_session)

        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        jti_a = str(uuid.uuid4())
        jti_b = str(uuid.uuid4())
        await repo.create(jti=jti_a, user_id=user_a.id, expires_at=expires_at)
        await repo.create(jti=jti_b, user_id=user_b.id, expires_at=expires_at)

        await repo.revoke_all_for_user(user_a.id)

        # User A's token is revoked
        assert (await repo.find_by_jti(jti_a)).used_at is not None
        # User B's token is NOT revoked
        assert (await repo.find_by_jti(jti_b)).used_at is None

    async def _seed_user(self, session: AsyncSession):
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-rt-repo")
        session.add(tenant)
        await session.flush()
        user = User(
            tenant_id=tenant.id, email="rt_repo@test.com",
            email_hash=hash_email("rt_repo@test.com"), password_hash="hash",
            nombre="RT", apellidos="Repo",
        )
        session.add(user)
        await session.flush()
        return tenant, user

    def _make_repo(self, session: AsyncSession):
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        return RefreshTokenRepository(session)


# ══════════════════════════════════════════════════════════════════════════════
# 5.5 RED — RecoveryTokenRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestRecoveryTokenRepository:
    """Suite: RecoveryTokenRepository — create, find_by_token, mark_used."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_recovery_token(self, test_session: AsyncSession):
        """GIVEN a RecoveryTokenRepository
        WHEN a RecoveryToken is created
        THEN it has id, token, user_id, expires_at, and used_at is None."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        token_str = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        rt = await repo.create(user_id=user.id, token=token_str, expires_at=expires_at)

        assert rt.id is not None
        assert rt.token == token_str
        assert rt.user_id == user.id
        assert rt.expires_at is not None
        assert rt.used_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_token_found(self, test_session: AsyncSession):
        """GIVEN a recovery token exists
        WHEN find_by_token is called with its token value
        THEN the token is returned."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        token_str = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
        created = await repo.create(user_id=user.id, token=token_str, expires_at=expires_at)

        found = await repo.find_by_token(token_str)
        assert found is not None
        assert found.id == created.id
        assert found.token == token_str

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_find_by_token_not_found(self, test_session: AsyncSession):
        """GIVEN no recovery token with the given value
        WHEN find_by_token is called
        THEN None is returned."""
        repo = self._make_repo(test_session)
        found = await repo.find_by_token("non-existent-token")
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_mark_used(self, test_session: AsyncSession):
        """GIVEN a recovery token exists
        WHEN mark_used is called
        THEN used_at is set."""
        tenant, user = await self._seed_user(test_session)
        repo = self._make_repo(test_session)

        token_str = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
        await repo.create(user_id=user.id, token=token_str, expires_at=expires_at)

        await repo.mark_used(token_str)
        found = await repo.find_by_token(token_str)
        assert found is not None
        assert found.used_at is not None

    async def _seed_user(self, session: AsyncSession):
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-rec-repo")
        session.add(tenant)
        await session.flush()
        user = User(
            tenant_id=tenant.id, email="rec_repo@test.com",
            email_hash=hash_email("rec_repo@test.com"), password_hash="hash",
            nombre="Rec", apellidos="Repo",
        )
        session.add(user)
        await session.flush()
        return tenant, user

    def _make_repo(self, session: AsyncSession):
        from app.repositories.recovery_token_repository import RecoveryTokenRepository
        return RecoveryTokenRepository(session)
