"""Tests for app.services.two_factor_service — enroll, verify, authenticate.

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
async def _seed_user(test_session, email="2fa_test@test.com", totp_enabled=False):
    """Helper: create tenant + user and return (tenant, user)."""
    from app.core.security import hash_email, hash_password
    from app.models.tenant import Tenant
    from app.models.user import User

    tenant = Tenant(name="2FA Test", slug="test-2fa-svc")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=email,
        email_hash=hash_email(email),
        password_hash=hash_password("password"),
        nombre="2FA",
        apellidos="Test",
        totp_enabled=totp_enabled,
    )
    test_session.add(user)
    await test_session.flush()
    return tenant, user


# ══════════════════════════════════════════════════════════════════════════════
# 8.1 RED — enroll_2fa
# ══════════════════════════════════════════════════════════════════════════════


class TestEnroll2FA:
    """Suite: enroll_2fa — generates secret and provisioning URI."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enroll_generates_secret_and_uri(self, test_session):
        """GIVEN a user without 2FA enabled
        WHEN enroll_2fa is called
        THEN a secret and provisioning_uri are returned."""
        from app.services.two_factor_service import enroll_2fa

        tenant, user = await _seed_user(test_session, email="enroll@test.com")
        result = await enroll_2fa(test_session, user)

        assert result.secret is not None
        assert len(result.secret) > 0
        assert result.provisioning_uri is not None
        assert result.provisioning_uri.startswith("otpauth://")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enroll_stores_secret_encrypted(self, test_session):
        """GIVEN a user without 2FA
        WHEN enroll_2fa is called
        THEN totp_secret is stored encrypted in the database."""
        from app.services.two_factor_service import enroll_2fa

        tenant, user = await _seed_user(test_session, email="enroll_store@test.com")
        await enroll_2fa(test_session, user)

        # Refresh user from DB to get the stored secret
        await test_session.refresh(user)
        assert user.totp_secret is not None
        # The secret should be encrypted (Fernet), not in base32 format
        assert not user.totp_secret.startswith("JBSW")  # not raw base32

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enroll_fails_if_already_enabled(self, test_session):
        """GIVEN a user with 2FA already enabled
        WHEN enroll_2fa is called
        THEN an error is raised."""
        from app.services.two_factor_service import enroll_2fa, TwoFactorAlreadyEnabledError

        tenant, user = await _seed_user(
            test_session, email="enroll_fail@test.com", totp_enabled=True,
        )
        with pytest.raises(TwoFactorAlreadyEnabledError):
            await enroll_2fa(test_session, user)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enroll_does_not_enable_2fa_yet(self, test_session):
        """GIVEN a user without 2FA
        WHEN enroll_2fa is called
        THEN totp_enabled remains False (must verify first)."""
        from app.services.two_factor_service import enroll_2fa

        tenant, user = await _seed_user(test_session, email="enroll_notyet@test.com")
        assert user.totp_enabled is False

        await enroll_2fa(test_session, user)
        await test_session.refresh(user)
        assert user.totp_enabled is False


# ══════════════════════════════════════════════════════════════════════════════
# 8.3 RED — verify_2fa_enroll
# ══════════════════════════════════════════════════════════════════════════════


class TestVerify2FA:
    """Suite: verify_2fa_enroll — confirms enrollment with TOTP code."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_valid_code_enables_2fa(self, test_session):
        """GIVEN a user with a stored totp_secret
        WHEN verify_2fa_enroll is called with a valid TOTP code
        THEN totp_enabled is set to True."""
        from app.services.two_factor_service import enroll_2fa, verify_2fa_enroll

        tenant, user = await _seed_user(test_session, email="verify_ok@test.com")
        enroll_result = await enroll_2fa(test_session, user)

        # Generate a valid TOTP code using the secret
        import pyotp
        totp = pyotp.TOTP(enroll_result.secret)
        valid_code = totp.now()

        result = await verify_2fa_enroll(test_session, user, valid_code)
        assert result is True

        await test_session.refresh(user)
        assert user.totp_enabled is True

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_invalid_code_returns_error(self, test_session):
        """GIVEN a user with a stored totp_secret
        WHEN verify_2fa_enroll is called with an invalid TOTP code
        THEN False is returned and 2FA remains disabled."""
        from app.services.two_factor_service import enroll_2fa, verify_2fa_enroll

        tenant, user = await _seed_user(test_session, email="verify_bad@test.com")
        await enroll_2fa(test_session, user)

        result = await verify_2fa_enroll(test_session, user, "000000")
        assert result is False

        await test_session.refresh(user)
        assert user.totp_enabled is False


# ══════════════════════════════════════════════════════════════════════════════
# 8.5 RED — authenticate_2fa
# ══════════════════════════════════════════════════════════════════════════════


class TestAuthenticate2FA:
    """Suite: authenticate_2fa — validates temp_token + TOTP, emits JWT pair."""

    async def _setup_user_with_2fa(self, test_session, email):
        """Create user, enroll 2FA, verify, return (user, totp_secret)."""
        tenant, user = await _seed_user(test_session, email=email, totp_enabled=False)
        from app.services.two_factor_service import enroll_2fa, verify_2fa_enroll

        enroll_result = await enroll_2fa(test_session, user)
        import pyotp

        totp = pyotp.TOTP(enroll_result.secret)
        verify_code = totp.now()
        await verify_2fa_enroll(test_session, user, verify_code)
        return user, enroll_result.secret

    def _make_temp_token(self, user_id, include_jti=True):
        """Create a temp token JWT."""
        from app.core.config import get_settings
        from jose import jwt as jose_jwt

        settings = get_settings()
        payload = {
            "sub": str(user_id),
            "jti": str(uuid.uuid4()) if include_jti else str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.TEMP_TOKEN_EXPIRE_MINUTES),
            "type": "temp",
        }
        return jose_jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_valid_temp_token_and_code_emits_jwt_pair(self, test_session):
        """GIVEN a valid temp_token and TOTP code
        WHEN authenticate_2fa is called
        THEN a TokenPair is returned."""
        from app.services.auth_service import TokenPair
        from app.services.two_factor_service import authenticate_2fa

        user, secret = await self._setup_user_with_2fa(
            test_session, "auth2fa_ok@test.com",
        )
        temp_token = self._make_temp_token(user.id)

        import pyotp
        fresh_code = pyotp.TOTP(secret).now()

        result = await authenticate_2fa(test_session, temp_token, fresh_code)
        assert isinstance(result, TokenPair)
        assert result.access_token is not None
        assert result.refresh_token is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_consumed_temp_token_fails(self, test_session):
        """GIVEN a temp_token that has already been consumed
        WHEN authenticate_2fa is called with it again
        THEN TempTokenConsumedError is raised."""
        from app.services.two_factor_service import (
            authenticate_2fa,
            TempTokenConsumedError,
        )

        user, secret = await self._setup_user_with_2fa(
            test_session, "auth2fa_reuse@test.com",
        )
        temp_token = self._make_temp_token(user.id)

        import pyotp
        first_code = pyotp.TOTP(secret).now()
        await authenticate_2fa(test_session, temp_token, first_code)

        # Second use — should fail (temp_token consumed)
        second_code = pyotp.TOTP(secret).now()
        with pytest.raises(TempTokenConsumedError):
            await authenticate_2fa(test_session, temp_token, second_code)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_invalid_totp_code_raises(self, test_session):
        """GIVEN a valid temp_token but invalid TOTP code
        WHEN authenticate_2fa is called
        THEN InvalidTOTPError is raised."""
        from app.services.two_factor_service import (
            authenticate_2fa,
            InvalidTOTPError,
        )

        user, secret = await self._setup_user_with_2fa(
            test_session, "auth2fa_badcode@test.com",
        )
        temp_token = self._make_temp_token(user.id)

        with pytest.raises(InvalidTOTPError):
            await authenticate_2fa(test_session, temp_token, "000000")
