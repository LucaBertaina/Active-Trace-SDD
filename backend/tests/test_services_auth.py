"""Tests for app.services.auth_service — authenticate_user, login, logout.

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
All DB-interacting tests use ``@pytest.mark.requires_db``.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from jose import JWTError
from jose import jwt as jose_jwt

# Import models at module level to register with Base.metadata
from app.models.recovery_token import RecoveryToken  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401


@pytest.mark.requires_db
@pytest.mark.asyncio
async def _seed_user(
    test_session,
    email="auth_test@test.com",
    password="valid_password_123",
    is_active=True,
    totp_enabled=False,
):
    """Helper: create tenant + user and return (tenant, user, plain_password)."""
    from app.core.security import hash_email, hash_password
    from app.models.tenant import Tenant
    from app.models.user import User

    tenant = Tenant(name="Auth Test", slug="test-auth-svc")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=email,
        email_hash=hash_email(email),
        password_hash=hash_password(password),
        nombre="Auth",
        apellidos="Test",
        is_active=is_active,
        totp_enabled=totp_enabled,
    )
    test_session.add(user)
    await test_session.flush()
    return tenant, user, password


# ══════════════════════════════════════════════════════════════════════════════
# 6.1 RED — authenticate_user
# ══════════════════════════════════════════════════════════════════════════════


class TestAuthenticateUser:
    """Suite: authenticate_user — credential validation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_valid_credentials_returns_user(self, test_session):
        """GIVEN valid email and password
        WHEN authenticate_user is called
        THEN the user is returned."""
        from app.services.auth_service import authenticate_user

        tenant, user, password = await _seed_user(test_session)
        result = await authenticate_user(test_session, tenant.id, "auth_test@test.com", password)
        assert result is not None
        assert result.id == user.id
        assert result.email == "auth_test@test.com"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_invalid_email_returns_none(self, test_session):
        """GIVEN an email not registered in the tenant
        WHEN authenticate_user is called
        THEN None is returned (no info disclosure)."""
        from app.services.auth_service import authenticate_user

        tenant, user, password = await _seed_user(test_session)
        result = await authenticate_user(
            test_session, tenant.id, "nonexistent@test.com", password,
        )
        assert result is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_invalid_password_returns_none(self, test_session):
        """GIVEN a valid email but wrong password
        WHEN authenticate_user is called
        THEN None is returned."""
        from app.services.auth_service import authenticate_user

        tenant, user, password = await _seed_user(test_session)
        result = await authenticate_user(
            test_session, tenant.id, "auth_test@test.com", "wrong_password",
        )
        assert result is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_inactive_user_raises(self, test_session):
        """GIVEN an inactive user with valid credentials
        WHEN authenticate_user is called
        THEN an exception is raised (account disabled)."""
        from app.services.auth_service import authenticate_user, InactiveUserError

        tenant, user, password = await _seed_user(
            test_session, email="inactive@test.com", is_active=False,
        )
        with pytest.raises(InactiveUserError):
            await authenticate_user(test_session, tenant.id, "inactive@test.com", password)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_id_resolved_from_user(self, test_session):
        """GIVEN valid credentials
        WHEN authenticate_user is called
        THEN the returned user's tenant_id matches the passed tenant_id."""
        from app.services.auth_service import authenticate_user

        tenant, user, password = await _seed_user(test_session)
        result = await authenticate_user(test_session, tenant.id, "auth_test@test.com", password)
        assert result is not None
        assert result.tenant_id == tenant.id


# ══════════════════════════════════════════════════════════════════════════════
# 6.3 RED — login
# ══════════════════════════════════════════════════════════════════════════════


class TestLogin:
    """Suite: login — token emission and 2FA gate."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_login_returns_token_pair_for_non_2fa(self, test_session):
        """GIVEN valid credentials for a user WITHOUT 2FA
        WHEN login is called
        THEN a TokenPair with access_token and refresh_token is returned."""
        from app.services.auth_service import login, TokenPair

        tenant, user, password = await _seed_user(test_session)
        result = await login(test_session, tenant.id, "auth_test@test.com", password)

        assert isinstance(result, TokenPair)
        assert result.access_token is not None
        assert result.refresh_token is not None

        # Verify the refresh token was persisted
        from app.models.refresh_token import RefreshToken
        rt_query = await test_session.execute(
            __import__("sqlalchemy").select(RefreshToken).where(RefreshToken.user_id == user.id)
        )
        rt = rt_query.unique().scalar_one_or_none()
        assert rt is not None
        assert rt.used_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_login_returns_temp_token_for_2fa_user(self, test_session):
        """GIVEN valid credentials for a user WITH 2FA enabled
        WHEN login is called
        THEN a TempTokenResult with temp_token is returned."""
        from app.services.auth_service import login, TempTokenResult

        tenant, user, password = await _seed_user(
            test_session, email="2fa_user@test.com", totp_enabled=True,
        )
        result = await login(test_session, tenant.id, "2fa_user@test.com", password)

        assert isinstance(result, TempTokenResult)
        assert result.temp_token is not None

        # Verify NO refresh token was created
        from app.models.refresh_token import RefreshToken
        from sqlalchemy import select
        rt_query = await test_session.execute(
            select(RefreshToken).where(RefreshToken.user_id == user.id)
        )
        rt = rt_query.unique().scalar_one_or_none()
        assert rt is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_login_invalid_credentials_returns_none(self, test_session):
        """GIVEN invalid credentials
        WHEN login is called
        THEN None is returned."""
        from app.services.auth_service import login

        tenant, user, password = await _seed_user(test_session)
        result = await login(test_session, tenant.id, "auth_test@test.com", "wrong_password")
        assert result is None


# ══════════════════════════════════════════════════════════════════════════════
# 6.5 RED — logout
# ══════════════════════════════════════════════════════════════════════════════


class TestLogout:
    """Suite: logout — marks refresh token as used."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_logout_marks_token_as_used(self, test_session):
        """GIVEN a valid refresh token
        WHEN logout is called
        THEN the refresh token is marked as used."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        from app.services.auth_service import logout

        tenant, user, password = await _seed_user(test_session, email="logout@test.com")

        # Create a refresh token and persist it
        refresh_token_str = create_refresh_token(str(user.id))
        rt_payload = verify_token(refresh_token_str, expected_type="refresh")

        rt_repo = RefreshTokenRepository(test_session)
        expires_at = datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc)
        await rt_repo.create(
            jti=rt_payload["jti"],
            user_id=user.id,
            expires_at=expires_at,
        )

        await logout(test_session, refresh_token_str)

        # Verify the token is now used
        rt = await rt_repo.find_by_jti(rt_payload["jti"])
        assert rt is not None
        assert rt.used_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_logout_with_expired_token_is_idempotent(self, test_session):
        """GIVEN an expired refresh token
        WHEN logout is called
        THEN no error is raised (idempotent)."""
        from app.services.auth_service import logout

        tenant, user, password = await _seed_user(test_session, email="logout_exp@test.com")

        # Create an expired refresh token
        from datetime import timedelta
        from app.core.config import get_settings
        from jose import jwt as jose_jwt

        settings = get_settings()
        expired_payload = {
            "sub": str(user.id),
            "jti": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
            "type": "refresh",
        }
        expired_token = jose_jwt.encode(expired_payload, settings.SECRET_KEY, algorithm="HS256")

        # Should not raise
        await logout(test_session, expired_token)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_logout_with_invalid_token_is_idempotent(self, test_session):
        """GIVEN an invalid refresh token (tampered)
        WHEN logout is called
        THEN no error is raised (idempotent)."""
        from app.services.auth_service import logout

        await logout(test_session, "tampered.token.value")


# ══════════════════════════════════════════════════════════════════════════════
# 7.1 RED + 7.3 TRIANGULATE — refresh (JWT rotation + reuse detection)
# ══════════════════════════════════════════════════════════════════════════════


class TestRefresh:
    """Suite: refresh — token rotation with reuse detection."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_refresh_rotates_token_pair(self, test_session):
        """GIVEN a valid, unused refresh token
        WHEN refresh is called
        THEN old token is marked used and a new pair is returned."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        from app.services.auth_service import refresh, TokenPair

        tenant, user, password = await _seed_user(test_session, email="refresh_rot@test.com")

        # Create and persist a refresh token
        old_refresh = create_refresh_token(str(user.id))
        old_payload = verify_token(old_refresh, expected_type="refresh")
        rt_repo = RefreshTokenRepository(test_session)
        await rt_repo.create(
            jti=old_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(old_payload["exp"], tz=timezone.utc),
        )

        result = await refresh(test_session, old_refresh)

        assert isinstance(result, TokenPair)
        assert result.access_token is not None
        assert result.refresh_token is not None
        assert result.refresh_token != old_refresh

        # Old token should be marked as used
        old_rt = await rt_repo.find_by_jti(old_payload["jti"])
        assert old_rt is not None
        assert old_rt.used_at is not None

        # New refresh token should be persisted
        new_payload = verify_token(result.refresh_token, expected_type="refresh")
        new_rt = await rt_repo.find_by_jti(new_payload["jti"])
        assert new_rt is not None
        assert new_rt.used_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_refresh_reused_token_revokes_all(self, test_session):
        """GIVEN an already-used refresh token
        WHEN refresh is called with the same token
        THEN all tokens for that user are revoked."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        from app.services.auth_service import refresh, TokenPair

        tenant, user, password = await _seed_user(test_session, email="refresh_reuse@test.com")

        # Create two refresh tokens for the same user
        rt_repo = RefreshTokenRepository(test_session)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        # Token A — will be used legitimately first
        token_a_str = create_refresh_token(str(user.id))
        payload_a = verify_token(token_a_str, expected_type="refresh")
        await rt_repo.create(jti=payload_a["jti"], user_id=user.id, expires_at=expires_at)

        # Token B — second valid token
        token_b_str = create_refresh_token(str(user.id))
        payload_b = verify_token(token_b_str, expected_type="refresh")
        await rt_repo.create(jti=payload_b["jti"], user_id=user.id, expires_at=expires_at)

        # Use token A legitimately — this succeeds
        result = await refresh(test_session, token_a_str)
        assert isinstance(result, TokenPair)

        # Now try to reuse token A — this should revoke ALL
        from app.services.auth_service import RefreshReuseError

        with pytest.raises(RefreshReuseError):
            await refresh(test_session, token_a_str)

        # Both token A and token B should now be revoked
        rt_a = await rt_repo.find_by_jti(payload_a["jti"])
        rt_b = await rt_repo.find_by_jti(payload_b["jti"])
        assert rt_a.used_at is not None
        assert rt_b.used_at is not None

        # Even the new token (from the legitimate refresh) should be revoked
        new_payload = verify_token(result.refresh_token, expected_type="refresh")
        new_rt = await rt_repo.find_by_jti(new_payload["jti"])
        assert new_rt.used_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_refresh_expired_token_raises(self, test_session):
        """GIVEN an expired refresh token
        WHEN refresh is called
        THEN an exception is raised."""
        from datetime import timedelta
        from app.core.config import get_settings
        from app.services.auth_service import refresh
        from jose import jwt as jose_jwt

        tenant, user, password = await _seed_user(test_session, email="refresh_exp@test.com")

        settings = get_settings()
        expired_payload = {
            "sub": str(user.id),
            "jti": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
            "type": "refresh",
        }
        expired_token = jose_jwt.encode(expired_payload, settings.SECRET_KEY, algorithm="HS256")

        with pytest.raises(Exception):  # JWTError propagates
            await refresh(test_session, expired_token)
