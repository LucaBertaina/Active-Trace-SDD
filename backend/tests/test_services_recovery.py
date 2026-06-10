"""Tests for app.services.recovery_service — forgot_password, reset_password.

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
All DB-interacting tests use ``@pytest.mark.requires_db``.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

# Import models at module level to register with Base.metadata
from app.models.recovery_token import RecoveryToken  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401


@pytest.mark.requires_db
@pytest.mark.asyncio
async def _seed_user(test_session, email="recovery@test.com"):
    """Helper: create tenant + user and return (tenant, user)."""
    from app.core.security import hash_email, hash_password
    from app.models.tenant import Tenant
    from app.models.user import User

    tenant = Tenant(name="Rec Test", slug="test-rec-svc")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=email,
        email_hash=hash_email(email),
        password_hash=hash_password("old_password_123"),
        nombre="Recovery",
        apellidos="Test",
    )
    test_session.add(user)
    await test_session.flush()
    return tenant, user


# ══════════════════════════════════════════════════════════════════════════════
# 9.1 RED — forgot_password
# ══════════════════════════════════════════════════════════════════════════════


class TestForgotPassword:
    """Suite: forgot_password — generates recovery token for existing email."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_forgot_creates_token_for_existing_email(self, test_session):
        """GIVEN an existing email
        WHEN forgot_password is called
        THEN a recovery token is created in the database."""
        from app.services.recovery_service import forgot_password

        tenant, user = await _seed_user(test_session, email="forgot@test.com")
        await forgot_password(test_session, "forgot@test.com")

        # Verify a recovery token was created for this user
        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one_or_none()
        assert token is not None
        assert token.used_at is None
        assert token.expires_at > datetime.now(timezone.utc)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_forgot_non_existing_email_returns_silently(self, test_session):
        """GIVEN a non-existing email
        WHEN forgot_password is called
        THEN no error is raised and no token is created (user enumeration prevention)."""
        from app.services.recovery_service import forgot_password

        await forgot_password(test_session, "nonexistent@test.com")

        # No token should be created
        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(select(RecoveryToken))
        tokens = query.unique().scalars().all()
        assert len(tokens) == 0


# ══════════════════════════════════════════════════════════════════════════════
# 9.3 RED — reset_password
# ══════════════════════════════════════════════════════════════════════════════


class TestResetPassword:
    """Suite: reset_password — validates token and updates password."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_valid_token_resets_password(self, test_session):
        """GIVEN a valid, unused, non-expired recovery token
        WHEN reset_password is called with a new password
        THEN the password is updated and the token is marked used."""
        from app.core.security import verify_password
        from app.services.recovery_service import forgot_password, reset_password

        tenant, user = await _seed_user(test_session, email="reset@test.com")
        await forgot_password(test_session, "reset@test.com")

        # Fetch the token from DB
        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one()

        await reset_password(test_session, token.token, "new_password_456")

        # Verify password was updated
        await test_session.refresh(user)
        assert verify_password("new_password_456", user.password_hash) is True
        assert verify_password("old_password_123", user.password_hash) is False

        # Verify token was marked used
        await test_session.refresh(token)
        assert token.used_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_invalid_token_raises(self, test_session):
        """GIVEN a non-existent recovery token
        WHEN reset_password is called
        THEN an error is raised."""
        from app.services.recovery_service import reset_password

        with pytest.raises(Exception):
            await reset_password(test_session, "non-existent-token", "new_pass")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_expired_token_raises(self, test_session):
        """GIVEN an expired recovery token
        WHEN reset_password is called
        THEN an error is raised."""
        from app.services.recovery_service import forgot_password, reset_password
        from app.services.recovery_service import RecoveryTokenExpiredError

        tenant, user = await _seed_user(test_session, email="reset_exp@test.com")
        await forgot_password(test_session, "reset_exp@test.com")

        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one()

        # Manually expire the token
        token.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        await test_session.flush()

        with pytest.raises(RecoveryTokenExpiredError):
            await reset_password(test_session, token.token, "new_pass")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_used_token_raises(self, test_session):
        """GIVEN a previously used recovery token
        WHEN reset_password is called
        THEN an error is raised."""
        from app.services.recovery_service import forgot_password, reset_password
        from app.services.recovery_service import RecoveryTokenUsedError

        tenant, user = await _seed_user(test_session, email="reset_used@test.com")
        await forgot_password(test_session, "reset_used@test.com")

        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one()

        # First use — should succeed
        await reset_password(test_session, token.token, "new_pass_1")

        # Second use — should fail (already used)
        with pytest.raises(RecoveryTokenUsedError):
            await reset_password(test_session, token.token, "new_pass_2")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reset_revokes_refresh_tokens(self, test_session):
        """GIVEN a valid reset
        WHEN reset_password is called
        THEN all refresh tokens for that user are revoked."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        from app.services.recovery_service import forgot_password, reset_password

        tenant, user = await _seed_user(test_session, email="reset_revoke@test.com")

        # Create a refresh token for the user
        rt_repo = RefreshTokenRepository(test_session)
        rt_str = create_refresh_token(str(user.id))
        rt_payload = verify_token(rt_str, expected_type="refresh")
        await rt_repo.create(
            jti=rt_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc),
        )

        # Forgot + reset
        await forgot_password(test_session, "reset_revoke@test.com")

        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one()

        await reset_password(test_session, token.token, "new_secure_pass")

        # Verify refresh token was revoked
        rt = await rt_repo.find_by_jti(rt_payload["jti"])
        assert rt is not None
        assert rt.used_at is not None
