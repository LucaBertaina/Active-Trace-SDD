"""Integration tests for the auth router — all endpoints via TestClient.

Runs against a real PostgreSQL database (requires_db marker).
Uses the ``test_session`` fixture for DB operations and overrides
the ``get_db`` dependency to inject the same session into the app.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from slowapi import Limiter
from slowapi.util import get_remote_address

# Import models at module level to register with Base.metadata
from app.models.recovery_token import RecoveryToken  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401

pytestmark = pytest.mark.requires_db


@pytest_asyncio.fixture(autouse=True)
async def reset_rate_limiter():
    """Reset the module-level slowapi rate limiter storage before each test.

    The ``@limiter.limit`` decorator on the login handler captures the
    module-level ``limiter`` singleton at decoration time, not at runtime.
    Without resetting the storage, login requests across different test
    functions would share the same rate-limit counter.
    """
    from app.core.rate_limit import limiter as _rl

    _rl._storage.reset()
    yield


# ── Seed helpers ──────────────────────────────────────────────────────────────


async def _seed_user(test_session, email="router_test@test.com", password="valid_password_123", totp_enabled=False, is_active=True):
    """Create a tenant + user in *test_session* and return (tenant, user, password)."""
    from app.core.security import hash_email, hash_password

    tenant = Tenant(name="Router Test", slug="test-router")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=email,
        email_hash=hash_email(email),
        password_hash=hash_password(password),
        nombre="Router",
        apellidos="Test",
        is_active=is_active,
        totp_enabled=totp_enabled,
    )
    test_session.add(user)
    await test_session.flush()
    return tenant, user, password


async def _make_access_token(user_id, tenant_id, roles=None):
    """Create a valid JWT access token for testing."""
    from app.core.security import create_access_token

    return create_access_token(
        data={
            "sub": str(user_id),
            "tenant_id": str(tenant_id),
            "roles": roles or [],
        },
    )


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def auth_app(test_session):
    """Create a FastAPI app without slowapi, ``get_db`` overridden.

    Slowapi is omitted from the test app so that rate limiting does
    not interfere with non-rate-limit tests.
    """
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    from app.api.v1.routers.auth import router as auth_router
    from app.api.v1.routers.health import router as health_router
    from app.core.dependencies import get_db

    app = FastAPI(title="activia-trace test", version="0.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Prevent slowapi from looking for a limiter on app.state
    # by setting a sentinel.  The @limiter.limit decorators on the
    # route handlers will check for request.app.state.limiter;
    # without it they'll raise — so we provide a dummy that
    # always passes (key_func returns unique per-request values).
    app.state.limiter = Limiter(key_func=lambda r: str(id(r)))

    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    return app


@pytest_asyncio.fixture
async def client(auth_app):
    """Return an ``AsyncClient`` wired to *auth_app*."""
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def rate_limited_app(test_session):
    """Create a FastAPI app WITH real slowapi rate limiting active.

    Used only for rate-limit-specific tests.
    """
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from slowapi import _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from app.core.rate_limit import limiter as real_limiter

    from app.api.v1.routers.auth import router as auth_router
    from app.api.v1.routers.health import router as health_router
    from app.core.dependencies import get_db

    app = FastAPI(title="activia-trace test (rate)", version="0.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Use the real module-level limiter (has "5/minute" registered for login)
    app.state.limiter = real_limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    return app


@pytest_asyncio.fixture
async def rate_client(rate_limited_app):
    """Return an ``AsyncClient`` wired to *rate_limited_app*."""
    transport = ASGITransport(app=rate_limited_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ══════════════════════════════════════════════════════════════════════════════
# Group 11 — Auth Router endpoints
# ══════════════════════════════════════════════════════════════════════════════


# ── 11.1 RED + 11.2 GREEN: POST /api/v1/auth/login ─────────────────────────


class TestLoginEndpoint:
    """Suite: POST /api/v1/auth/login."""

    @pytest.mark.asyncio
    async def test_login_happy_path_returns_token_pair(self, test_session, client):
        """GIVEN valid credentials for a non-2FA user
        WHEN POST /api/v1/auth/login
        THEN 200 + access_token + refresh_token."""
        tenant, user, password = await _seed_user(test_session)

        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "router_test@test.com", "password": password},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert "token_type" in body
        assert "expires_in" in body

    @pytest.mark.asyncio
    async def test_login_invalid_creds_returns_401(self, test_session, client):
        """GIVEN invalid credentials
        WHEN POST /api/v1/auth/login
        THEN 401 + error detail."""
        tenant, user, password = await _seed_user(test_session, email="wrong@test.com")

        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrong@test.com", "password": "wrong_password"},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_login_2fa_flow_returns_temp_token(self, test_session, client):
        """GIVEN valid credentials for a 2FA-enabled user
        WHEN POST /api/v1/auth/login
        THEN 200 + requires_2fa + temp_token."""
        tenant, user, password = await _seed_user(
            test_session, email="2fa_flow@test.com", totp_enabled=True,
        )

        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "2fa_flow@test.com", "password": password},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body.get("requires_2fa") is True
        assert "temp_token" in body

    @pytest.mark.asyncio
    async def test_login_inactive_user_returns_403(self, test_session, client):
        """GIVEN an inactive user
        WHEN POST /api/v1/auth/login
        THEN 403."""
        tenant, user, password = await _seed_user(
            test_session, email="inactive@test.com", is_active=False,
        )

        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "inactive@test.com", "password": password},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 403, resp.text

    @pytest.mark.asyncio
    async def test_login_without_tenant_header_resolves_tenant(self, test_session, client):
        """GIVEN no X-Tenant-ID header
        WHEN POST /api/v1/auth/login
        THEN 200 (tenant auto-resolved from active tenants)."""
        tenant, user, password = await _seed_user(test_session)

        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "router_test@test.com", "password": password},
            # No X-Tenant-ID header — now auto-resolves
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data


# ── 11.3 GREEN: POST /api/v1/auth/refresh ────────────────────────────────────


class TestRefreshEndpoint:
    """Suite: POST /api/v1/auth/refresh."""

    @pytest.mark.asyncio
    async def test_refresh_valid_token_returns_new_pair(self, test_session, client):
        """GIVEN a valid, unused refresh token
        WHEN POST /api/v1/auth/refresh
        THEN 200 + new access + refresh token."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository

        tenant, user, password = await _seed_user(test_session, email="refresh_ok@test.com")
        rt_str = create_refresh_token(str(user.id))
        rt_payload = verify_token(rt_str, expected_type="refresh")

        rt_repo = RefreshTokenRepository(test_session)
        await rt_repo.create(
            jti=rt_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc),
        )
        await test_session.flush()

        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": rt_str},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["refresh_token"] != rt_str

    @pytest.mark.asyncio
    async def test_refresh_invalid_token_returns_401(self, test_session, client):
        """GIVEN an invalid refresh token
        WHEN POST /api/v1/auth/refresh
        THEN 401."""
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.value"},
        )
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_refresh_reuse_detected_returns_401(self, test_session, client):
        """GIVEN a refresh token that was already used
        WHEN POST /api/v1/auth/refresh
        THEN 401 + reuse detection."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository
        from app.services.auth_service import refresh as refresh_service

        tenant, user, password = await _seed_user(test_session, email="refresh_reuse_e2e@test.com")
        rt_str = create_refresh_token(str(user.id))
        rt_payload = verify_token(rt_str, expected_type="refresh")
        rt_repo = RefreshTokenRepository(test_session)
        await rt_repo.create(
            jti=rt_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc),
        )
        await test_session.flush()

        # Use it legitimately first
        await refresh_service(test_session, rt_str)
        await test_session.flush()

        # Try to reuse it via the endpoint
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": rt_str},
        )
        assert resp.status_code == 401, resp.text


# ── 11.4 GREEN: POST /api/v1/auth/logout ─────────────────────────────────────


class TestLogoutEndpoint:
    """Suite: POST /api/v1/auth/logout."""

    @pytest.mark.asyncio
    async def test_logout_valid_token_returns_200(self, test_session, client):
        """GIVEN a valid refresh token
        WHEN POST /api/v1/auth/logout
        THEN 200 + success message."""
        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository

        tenant, user, password = await _seed_user(test_session, email="logout_e2e@test.com")
        rt_str = create_refresh_token(str(user.id))
        rt_payload = verify_token(rt_str, expected_type="refresh")
        rt_repo = RefreshTokenRepository(test_session)
        await rt_repo.create(
            jti=rt_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc),
        )
        await test_session.flush()

        resp = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": rt_str},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json().get("detail") == "Logged out"

        stored = await rt_repo.find_by_jti(rt_payload["jti"])
        assert stored is not None
        assert stored.used_at is not None

    @pytest.mark.asyncio
    async def test_logout_invalid_token_is_idempotent(self, test_session, client):
        """GIVEN an invalid refresh token
        WHEN POST /api/v1/auth/logout
        THEN 200 (idempotent)."""
        resp = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "invalid.token.here"},
        )
        assert resp.status_code == 200, resp.text


# ── 11.5 GREEN: POST /api/v1/auth/2fa/enroll ─────────────────────────────────


class TestEnroll2FAEndpoint:
    """Suite: POST /api/v1/auth/2fa/enroll."""

    @pytest.mark.asyncio
    async def test_enroll_returns_secret_and_uri(self, test_session, client):
        """GIVEN an authenticated user without 2FA
        WHEN POST /api/v1/auth/2fa/enroll
        THEN 200 + secret + provisioning_uri."""
        tenant, user, password = await _seed_user(test_session, email="enroll_endpoint@test.com")
        token = await _make_access_token(user.id, tenant.id)

        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "secret" in body
        assert "provisioning_uri" in body
        assert body["provisioning_uri"].startswith("otpauth://")

    @pytest.mark.asyncio
    async def test_enroll_without_auth_returns_401(self, test_session, client):
        """GIVEN no Authorization header
        WHEN POST /api/v1/auth/2fa/enroll
        THEN 401."""
        resp = await client.post("/api/v1/auth/2fa/enroll")
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_enroll_when_already_enabled_returns_409(self, test_session, client):
        """GIVEN a user with 2FA already enabled
        WHEN POST /api/v1/auth/2fa/enroll
        THEN 409."""
        tenant, user, password = await _seed_user(
            test_session, email="enroll_already@test.com", totp_enabled=True,
        )
        token = await _make_access_token(user.id, tenant.id)

        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 409, resp.text


# ── 11.6 GREEN: POST /api/v1/auth/2fa/verify ─────────────────────────────────


class TestVerify2FAEndpoint:
    """Suite: POST /api/v1/auth/2fa/verify."""

    @pytest.mark.asyncio
    async def test_verify_valid_code_enables_2fa(self, test_session, client):
        """GIVEN an enrolled user with valid TOTP code
        WHEN POST /api/v1/auth/2fa/verify
        THEN 200."""
        from app.services.two_factor_service import enroll_2fa

        tenant, user, password = await _seed_user(
            test_session, email="verify_endpoint@test.com",
        )
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(test_session, tenant_id=tenant.id)
        db_user = await user_repo.find_by_id(user.id)
        enroll_result = await enroll_2fa(test_session, db_user)

        import pyotp

        totp = pyotp.TOTP(enroll_result.secret)
        valid_code = totp.now()

        token = await _make_access_token(user.id, tenant.id)
        resp = await client.post(
            "/api/v1/auth/2fa/verify",
            json={"totp_code": valid_code},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200, resp.text

    @pytest.mark.asyncio
    async def test_verify_invalid_code_returns_400(self, test_session, client):
        """GIVEN an invalid TOTP code
        WHEN POST /api/v1/auth/2fa/verify
        THEN 400."""
        from app.services.two_factor_service import enroll_2fa

        tenant, user, password = await _seed_user(
            test_session, email="verify_bad_endpoint@test.com",
        )
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(test_session, tenant_id=tenant.id)
        db_user = await user_repo.find_by_id(user.id)
        await enroll_2fa(test_session, db_user)

        token = await _make_access_token(user.id, tenant.id)
        resp = await client.post(
            "/api/v1/auth/2fa/verify",
            json={"totp_code": "000000"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 400, resp.text


# ── 11.7 GREEN: POST /api/v1/auth/2fa/authenticate ───────────────────────────


class TestAuthenticate2FAEndpoint:
    """Suite: POST /api/v1/auth/2fa/authenticate."""

    @pytest.mark.asyncio
    async def test_authenticate_valid_returns_jwt_pair(self, test_session, client):
        """GIVEN a valid temp_token + TOTP code
        WHEN POST /api/v1/auth/2fa/authenticate
        THEN 200 + access + refresh tokens."""
        from app.services.two_factor_service import enroll_2fa, verify_2fa_enroll

        tenant, user, password = await _seed_user(
            test_session, email="auth2fa_e2e_endpoint@test.com",
        )
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(test_session, tenant_id=tenant.id)
        db_user = await user_repo.find_by_id(user.id)
        enroll_result = await enroll_2fa(test_session, db_user)

        import pyotp

        totp = pyotp.TOTP(enroll_result.secret)
        verify_code = totp.now()
        await verify_2fa_enroll(test_session, db_user, verify_code)
        await test_session.flush()
        db_user.totp_enabled = True
        await test_session.flush()

        # Login to get a temp_token
        from app.services.auth_service import login, TempTokenResult

        login_result = await login(test_session, tenant.id, "auth2fa_e2e_endpoint@test.com", password)
        assert isinstance(login_result, TempTokenResult)

        fresh_code = pyotp.TOTP(enroll_result.secret).now()

        resp = await client.post(
            "/api/v1/auth/2fa/authenticate",
            json={"temp_token": login_result.temp_token, "totp_code": fresh_code},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body

    @pytest.mark.asyncio
    async def test_authenticate_invalid_temp_token_returns_401(self, test_session, client):
        """GIVEN an invalid temp_token
        WHEN POST /api/v1/auth/2fa/authenticate
        THEN 401."""
        resp = await client.post(
            "/api/v1/auth/2fa/authenticate",
            json={"temp_token": "invalid.token.value", "totp_code": "123456"},
        )
        assert resp.status_code == 401, resp.text


# ── 11.8 GREEN: POST /api/v1/auth/forgot ─────────────────────────────────────


class TestForgotEndpoint:
    """Suite: POST /api/v1/auth/forgot."""

    @pytest.mark.asyncio
    async def test_forgot_existing_email_returns_200(self, test_session, client):
        """GIVEN an existing email
        WHEN POST /api/v1/auth/forgot
        THEN 200 + success message."""
        tenant, user, password = await _seed_user(test_session, email="forgot_e2e@test.com")

        resp = await client.post(
            "/api/v1/auth/forgot",
            json={"email": "forgot_e2e@test.com"},
        )
        assert resp.status_code == 200, resp.text
        assert "detail" in resp.json()

    @pytest.mark.asyncio
    async def test_forgot_nonexistent_email_returns_200(self, test_session, client):
        """GIVEN a non-existing email
        WHEN POST /api/v1/auth/forgot
        THEN 200 (no user enumeration)."""
        resp = await client.post(
            "/api/v1/auth/forgot",
            json={"email": "doesnotexist@test.com"},
        )
        assert resp.status_code == 200, resp.text


# ── 11.9 GREEN: POST /api/v1/auth/reset ──────────────────────────────────────


class TestResetEndpoint:
    """Suite: POST /api/v1/auth/reset."""

    @pytest.mark.asyncio
    async def test_reset_valid_token_returns_200(self, test_session, client):
        """GIVEN a valid recovery token
        WHEN POST /api/v1/auth/reset
        THEN 200 + password updated."""
        from app.services.recovery_service import forgot_password

        tenant, user, password = await _seed_user(test_session, email="reset_e2e@test.com")
        await forgot_password(test_session, "reset_e2e@test.com")
        await test_session.flush()

        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id)
        )
        token = query.unique().scalar_one()

        resp = await client.post(
            "/api/v1/auth/reset",
            json={"token": token.token, "new_password": "new_secure_pass_456"},
        )
        assert resp.status_code == 200, resp.text

    @pytest.mark.asyncio
    async def test_reset_invalid_token_returns_400(self, test_session, client):
        """GIVEN an invalid recovery token
        WHEN POST /api/v1/auth/reset
        THEN 400."""
        resp = await client.post(
            "/api/v1/auth/reset",
            json={"token": "invalid-token", "new_password": "new_pass"},
        )
        assert resp.status_code == 400, resp.text


# ── 11.10 TRIANGULATE: tenant_id immutability ────────────────────────────────


class TestTenantImmutability:
    """Suite: tenant_id comes from user record, NOT from request body."""

    @pytest.mark.asyncio
    async def test_tenant_id_from_jwt_not_body(self, test_session, client):
        """GIVEN a valid access token with tenant_id=A
        WHEN POST /api/v1/auth/2fa/enroll (which uses get_current_user)
        THEN the tenant_id used is the one from the JWT, not request body."""
        tenant, user, password = await _seed_user(test_session, email="tenant_immut@test.com")
        token = await _make_access_token(user.id, tenant.id)

        # The enroll endpoint looks up the user using the tenant_id from JWT
        # If the user is found, it means tenant_id from JWT was used
        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {token}"},
        )
        # Should succeed (200) since the user exists in the JWT's tenant scope
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"


# ══════════════════════════════════════════════════════════════════════════════
# Group 12 — get_current_user Dependency
# ══════════════════════════════════════════════════════════════════════════════


class TestGetCurrentUserDependency:
    """Suite: get_current_user rejects bad tokens and returns correct user."""

    @pytest.mark.asyncio
    async def test_missing_auth_header_returns_401(self, test_session, client):
        """GIVEN no Authorization header
        WHEN accessing a protected endpoint
        THEN 401."""
        resp = await client.post("/api/v1/auth/2fa/enroll")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_expired_token_returns_401(self, test_session, client):
        """GIVEN an expired access token
        WHEN accessing a protected endpoint
        THEN 401."""
        from app.core.security import create_access_token
        from datetime import timedelta

        tenant, user, password = await _seed_user(test_session, email="expired@test.com")
        token = create_access_token(
            data={"sub": str(user.id), "tenant_id": str(tenant.id), "roles": []},
            expires_delta=timedelta(seconds=-1),  # expired
        )

        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_invalid_signature_returns_401(self, test_session, client):
        """GIVEN a token with invalid signature
        WHEN accessing a protected endpoint
        THEN 401."""
        tenant, user, password = await _seed_user(test_session, email="bad_sig@test.com")

        from app.core.security import create_access_token

        valid = create_access_token(
            data={"sub": str(user.id), "tenant_id": str(tenant.id), "roles": []},
        )
        parts = valid.rsplit(".", 1)
        tampered = parts[0] + ".INVALIDSIGNATURE"

        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {tampered}"},
        )
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_refresh_token_not_allowed_for_protected(self, test_session, client):
        """GIVEN a refresh token (type="refresh")
        WHEN used to access a protected endpoint
        THEN 401."""
        from app.core.security import create_refresh_token

        tenant, user, password = await _seed_user(test_session, email="refresh_not_allowed@test.com")
        rt = create_refresh_token(str(user.id))

        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {rt}"},
        )
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_protected_endpoint_resolves_current_user(self, test_session, client):
        """GIVEN a valid access token
        WHEN accessing a protected endpoint
        THEN the endpoint uses CurrentUser matching token claims."""
        tenant, user, password = await _seed_user(
            test_session, email="current_user_resolve@test.com",
        )
        token = await _make_access_token(user.id, tenant.id, roles=["admin"])

        # If get_current_user resolves correctly, the enroll endpoint
        # will find the user and return 200 (enroll success).
        resp = await client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"


# ══════════════════════════════════════════════════════════════════════════════
# Group 13 — Rate Limiting
# ══════════════════════════════════════════════════════════════════════════════

# NOTE: The rate limit tests use ``rate_client`` which has the real slowapi
# limiter active with "5/minute" on the login endpoint.
# To avoid interference between tests, these are ordered and isolated.


class TestRateLimiting:
    """Suite: rate limiting on login endpoint (5/minute).

    NOTE: Uses a single test function because the module-level real_limiter
    shares its in-memory state across the test session. Splitting into
    multiple test functions would cause cross-test interference.
    """

    @pytest.mark.asyncio
    async def test_rate_limit_5_per_minute_with_headers(self, test_session, rate_client):
        """WHEN 6 rapid login requests with invalid credentials
        THEN the 6th returns 429
        AND rate-limit headers are present on the 429 response."""
        tenant, user, password = await _seed_user(
            test_session, email="ratelimit_combined@test.com",
        )

        # ── Make 5 rapid failed attempts ──────────────────────────────
        for i in range(5):
            resp = await rate_client.post(
                "/api/v1/auth/login",
                json={"email": f"ratelimit_combined{i}@test.com", "password": "wrong"},
                headers={"X-Tenant-ID": str(tenant.id)},
            )
            assert resp.status_code in (401, 429), f"Attempt {i+1}: {resp.status_code}"

        # ── The 6th attempt should be rate-limited ────────────────────
        resp = await rate_client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit_6th@test.com", "password": "wrong"},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 429, f"Expected 429, got {resp.status_code}: {resp.text}"

        # ── Verify rate-limit headers on the 429 response ─────────────
        headers = resp.headers
        has_rate_limit_headers = (
            "X-RateLimit-Limit" in headers
            or "Retry-After" in headers
            or any("ratelimit" in k.lower() for k in headers)
        )
        assert has_rate_limit_headers, (
            f"Expected rate-limit headers in 429 response, got: {dict(headers)}"
        )
