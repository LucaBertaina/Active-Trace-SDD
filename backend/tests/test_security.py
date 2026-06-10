"""Tests for app.core.security — JWT, password hashing, email hash, dependencies.

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from jose import JWTError
from jose import jwt as jose_jwt

from app.core.config import get_settings


# ══════════════════════════════════════════════════════════════════════════════
# 2.1–2.3: create_access_token
# ══════════════════════════════════════════════════════════════════════════════

class TestCreateAccessToken:
    """Suite: create_access_token produces valid JWT with expected claims."""

    def test_create_access_token_contains_required_claims(self):
        """WHEN create_access_token is called with sub, tenant_id, roles
        THEN the resulting token contains the required claims
        AND type="access", AND exp is set."""
        from app.core.security import create_access_token

        settings = get_settings()
        user_id = str(uuid.uuid4())
        tenant_id = str(uuid.uuid4())
        roles = ["admin"]

        token = create_access_token(
            data={"sub": user_id, "tenant_id": tenant_id, "roles": roles},
        )
        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"],
        )

        assert payload["sub"] == user_id
        assert payload["tenant_id"] == tenant_id
        assert payload["roles"] == roles
        assert payload["type"] == "access"
        assert "exp" in payload

    def test_create_access_token_includes_exp_based_on_delta(self):
        """WHEN expires_delta is provided
        THEN exp claim reflects the delta from now."""
        from app.core.security import create_access_token

        settings = get_settings()
        delta = timedelta(minutes=30)
        token = create_access_token(
            data={"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "roles": []},
            expires_delta=delta,
        )
        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"],
        )

        expected_max = datetime.now(timezone.utc) + delta + timedelta(seconds=5)
        expected_min = datetime.now(timezone.utc) + delta - timedelta(seconds=5)
        exp_dt = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        assert expected_min <= exp_dt <= expected_max

    def test_create_access_token_default_exp_uses_settings(self):
        """WHEN no expires_delta is provided
        THEN exp defaults to ACCESS_TOKEN_EXPIRE_MINUTES (15 min)."""
        from app.core.security import create_access_token

        settings = get_settings()
        token = create_access_token(
            data={"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "roles": []},
        )
        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"],
        )

        expected_max = datetime.now(timezone.utc) + timedelta(minutes=15) + timedelta(seconds=5)
        expected_min = datetime.now(timezone.utc) + timedelta(minutes=15) - timedelta(seconds=5)
        exp_dt = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        assert expected_min <= exp_dt <= expected_max


# ══════════════════════════════════════════════════════════════════════════════
# 2.3: TRIANGULATE — modified signature raises JWTError
# ══════════════════════════════════════════════════════════════════════════════

class TestAccessTokenSignature:
    """Suite: access token with tampered signature is rejected."""

    def test_tampered_signature_raises_jwt_error(self):
        """WHEN a valid access token has its signature modified
        THEN JWTError is raised on decode."""
        from app.core.security import create_access_token

        settings = get_settings()
        token = create_access_token(
            data={"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "roles": []},
        )
        # Tamper the signature part (after the last dot)
        parts = token.rsplit(".", 1)
        tampered = parts[0] + ".INVALIDSIGNATURE"

        with pytest.raises(JWTError):
            jose_jwt.decode(tampered, settings.SECRET_KEY, algorithms=["HS256"])


# ══════════════════════════════════════════════════════════════════════════════
# 2.4–2.5: create_refresh_token
# ══════════════════════════════════════════════════════════════════════════════

class TestCreateRefreshToken:
    """Suite: create_refresh_token produces JWT with jti, type="refresh", sub."""

    def test_create_refresh_token_contains_jti_and_type(self):
        """WHEN create_refresh_token is called with a user_id
        THEN the token contains jti, type="refresh", sub, and exp."""
        from app.core.security import create_refresh_token

        settings = get_settings()
        user_id = str(uuid.uuid4())

        token = create_refresh_token(user_id)
        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"],
        )

        assert payload["sub"] == user_id
        assert payload["type"] == "refresh"
        assert "jti" in payload
        assert uuid.UUID(payload["jti"])  # valid UUID
        assert "exp" in payload

    def test_create_refresh_token_default_exp_uses_settings(self):
        """WHEN create_refresh_token is called
        THEN exp defaults to REFRESH_TOKEN_EXPIRE_DAYS (7 days)."""
        from app.core.security import create_refresh_token

        settings = get_settings()
        token = create_refresh_token(str(uuid.uuid4()))
        payload = jose_jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"],
        )

        expected_max = datetime.now(timezone.utc) + timedelta(days=7) + timedelta(seconds=5)
        expected_min = datetime.now(timezone.utc) + timedelta(days=7) - timedelta(seconds=5)
        exp_dt = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        assert expected_min <= exp_dt <= expected_max

    def test_create_refresh_token_different_jti_each_call(self):
        """WHEN create_refresh_token is called twice with same user_id
        THEN each token has a different jti."""
        from app.core.security import create_refresh_token

        settings = get_settings()
        user_id = str(uuid.uuid4())

        token1 = create_refresh_token(user_id)
        token2 = create_refresh_token(user_id)
        payload1 = jose_jwt.decode(token1, settings.SECRET_KEY, algorithms=["HS256"])
        payload2 = jose_jwt.decode(token2, settings.SECRET_KEY, algorithms=["HS256"])

        assert payload1["jti"] != payload2["jti"]


# ══════════════════════════════════════════════════════════════════════════════
# 2.6–2.7: verify_token
# ══════════════════════════════════════════════════════════════════════════════

class TestVerifyToken:
    """Suite: verify_token decodes valid tokens and rejects invalid ones."""

    def test_verify_token_returns_payload_for_valid_access_token(self):
        """WHEN verify_token is called with a valid access token
        THEN it returns the decoded payload with all claims."""
        from app.core.security import create_access_token, verify_token

        user_id = str(uuid.uuid4())
        tenant_id = str(uuid.uuid4())
        roles = ["profesor"]

        token = create_access_token(
            data={"sub": user_id, "tenant_id": tenant_id, "roles": roles},
        )
        payload = verify_token(token, expected_type="access")

        assert payload["sub"] == user_id
        assert payload["tenant_id"] == tenant_id
        assert payload["roles"] == roles
        assert payload["type"] == "access"

    def test_verify_token_returns_payload_for_valid_refresh_token(self):
        """WHEN verify_token is called with a valid refresh token
        THEN it returns the decoded payload."""
        from app.core.security import create_refresh_token, verify_token

        user_id = str(uuid.uuid4())
        token = create_refresh_token(user_id)
        payload = verify_token(token, expected_type="refresh")

        assert payload["sub"] == user_id
        assert payload["type"] == "refresh"
        assert "jti" in payload

    def test_verify_token_raises_for_expired_token(self):
        """WHEN verify_token is called with a token whose exp is in the past
        THEN it raises JWTError."""
        from app.core.security import create_access_token, verify_token

        # Create a token with negative delta so it's already expired
        token = create_access_token(
            data={"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "roles": []},
            expires_delta=timedelta(seconds=-1),
        )

        with pytest.raises(JWTError):
            verify_token(token, expected_type="access")

    def test_verify_token_raises_for_tampered_token(self):
        """WHEN verify_token is called with a tampered token
        THEN it raises JWTError."""
        from app.core.security import verify_token

        with pytest.raises(JWTError):
            verify_token("tampered.token.value", expected_type="access")

    def test_verify_token_raises_for_wrong_type(self):
        """WHEN verify_token is called with expected_type mismatch
        THEN it raises JWTError."""
        from app.core.security import create_access_token, verify_token

        token = create_access_token(
            data={"sub": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()), "roles": []},
        )

        with pytest.raises(JWTError, match="Token type mismatch"):
            verify_token(token, expected_type="refresh")


# ══════════════════════════════════════════════════════════════════════════════
# 2.8–2.9: hash_password / verify_password
# ══════════════════════════════════════════════════════════════════════════════

class TestPasswordHashing:
    """Suite: hash_password and verify_password with Argon2id."""

    def test_hash_password_returns_argon2id_hash(self):
        """WHEN hash_password is called with a plain password
        THEN it returns a string starting with $argon2id$."""
        from app.core.security import hash_password

        hashed = hash_password("secure_password_123")
        assert hashed.startswith("$argon2id$")

    def test_verify_password_correct(self):
        """WHEN verify_password is called with the correct plaintext
        THEN it returns True."""
        from app.core.security import hash_password, verify_password

        plain = "secure_password_123"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_password_incorrect(self):
        """WHEN verify_password is called with wrong plaintext
        THEN it returns False."""
        from app.core.security import hash_password, verify_password

        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_password_different_each_time(self):
        """WHEN the same password is hashed twice
        THEN the hashes are different (Argon2id uses random salt)."""
        from app.core.security import hash_password

        plain = "password"
        h1 = hash_password(plain)
        h2 = hash_password(plain)
        assert h1 != h2
        # Both still verify correctly
        from app.core.security import verify_password
        assert verify_password(plain, h1) is True
        assert verify_password(plain, h2) is True


# ══════════════════════════════════════════════════════════════════════════════
# 2.10–2.11: hash_email
# ══════════════════════════════════════════════════════════════════════════════

class TestHashEmail:
    """Suite: hash_email produces deterministic, lowercase SHA-256."""

    def test_hash_email_is_deterministic(self):
        """WHEN hash_email is called twice with same email
        THEN the result is identical."""
        from app.core.security import hash_email

        email = "User@Example.com"
        h1 = hash_email(email)
        h2 = hash_email(email)
        assert h1 == h2

    def test_hash_email_is_lowercase_normalized(self):
        """WHEN hash_email is called with mixed-case email
        THEN the hash equals hash_email(lower(email))."""
        from app.core.security import hash_email

        mixed = "User@Example.com"
        lower = "user@example.com"
        assert hash_email(mixed) == hash_email(lower)

    def test_hash_email_returns_hex_string(self):
        """WHEN hash_email is called
        THEN the result is a 64-character hex string (SHA-256)."""
        from app.core.security import hash_email

        result = hash_email("test@example.com")
        assert len(result) == 64
        int(result, 16)  # raises ValueError if not hex

    def test_hash_email_strips_whitespace(self):
        """WHEN hash_email is called with leading/trailing whitespace
        THEN the whitespace is stripped before hashing."""
        from app.core.security import hash_email

        assert hash_email("  user@example.com  ") == hash_email("user@example.com")


# ══════════════════════════════════════════════════════════════════════════════
# 2.12–2.13: require_current_user
# ══════════════════════════════════════════════════════════════════════════════

class TestRequireCurrentUser:
    """Suite: require_current_user dependency raises 401 without Bearer header."""

    @pytest.mark.asyncio
    async def test_require_current_user_raises_401_without_auth_header(self):
        """WHEN require_current_user is invoked without Authorization header
        (credentials=None) THEN it raises an HTTPException with status 401."""
        from app.core.security import require_current_user

        with pytest.raises(Exception) as exc_info:
            await require_current_user(credentials=None)

        assert exc_info.value.status_code == 401  # type: ignore[union-attr]
        assert "Not authenticated" in str(exc_info.value.detail)  # type: ignore[union-attr]
