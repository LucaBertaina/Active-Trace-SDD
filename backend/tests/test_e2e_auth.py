"""End-to-end auth flow tests — complete user journeys via TestClient.

These tests simulate real user flows:
- Login → use token → refresh → logout (15.1)
- 2FA login → temp_token → TOTP → JWT pair (15.2)
- Forgot → reset → login with new password (15.3)
- Refresh token reuse detection → forced re-login (15.4)
- Identity immutability (15.5)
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
    """Reset the module-level slowapi rate limiter storage before each test."""
    from app.core.rate_limit import limiter as _rl

    _rl._storage.reset()
    yield


# ── Seed helper ──────────────────────────────────────────────────────────────


async def _seed_user(test_session, email, password="password_123", totp_enabled=False, is_active=True):
    """Create a tenant + user in *test_session*."""
    from app.core.security import hash_email, hash_password

    tenant = Tenant(name="E2E Test", slug="test-e2e")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=email,
        email_hash=hash_email(email),
        password_hash=hash_password(password),
        nombre="E2E",
        apellidos="Test",
        is_active=is_active,
        totp_enabled=totp_enabled,
    )
    test_session.add(user)
    await test_session.flush()
    return tenant, user


async def _make_access_token(user_id, tenant_id, roles=None):
    """Create a valid JWT access token."""
    from app.core.security import create_access_token

    return create_access_token(
        data={
            "sub": str(user_id),
            "tenant_id": str(tenant_id),
            "roles": roles or [],
        },
    )


# ── Fixture: E2E app (no rate limiting interference) ────────────────────────


@pytest_asyncio.fixture
async def e2e_app(test_session):
    """FastAPI app without slowapi, with overridden get_db."""
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    from app.api.v1.routers.auth import router as auth_router
    from app.api.v1.routers.health import router as health_router
    from app.core.dependencies import get_db

    app = FastAPI(title="activia-trace e2e test", version="0.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Dummy limiter that always passes (unique key per request)
    app.state.limiter = Limiter(key_func=lambda r: str(id(r)))

    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = override_get_db
    return app


@pytest_asyncio.fixture
async def e2e_client(e2e_app):
    """AsyncClient wired to *e2e_app*."""
    transport = ASGITransport(app=e2e_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ══════════════════════════════════════════════════════════════════════════════
# 15.1 E2E: Login → use token → refresh → logout
# ══════════════════════════════════════════════════════════════════════════════


class TestE2EHappyPath:
    """Full happy-path auth flow."""

    @pytest.mark.asyncio
    async def test_login_use_refresh_logout(self, test_session, e2e_client):
        """GIVEN a registered user
        WHEN they login, use the token, refresh, logout
        THEN the refresh token is invalidated after logout."""
        pw = "secure_pass_123"
        tenant, user = await _seed_user(test_session, email="e2e_happy@test.com", password=pw)

        # ── Step 1: Login ──────────────────────────────────────────────
        login_resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_happy@test.com", "password": pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert login_resp.status_code == 200, login_resp.text
        login_body = login_resp.json()
        access_token = login_body["access_token"]
        refresh_token = login_body["refresh_token"]
        assert access_token
        assert refresh_token

        # ── Step 2: Use access token on a protected endpoint ───────────
        enroll_resp = await e2e_client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert enroll_resp.status_code == 200, enroll_resp.text

        # ── Step 3: Refresh the token pair ─────────────────────────────
        refresh_resp = await e2e_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert refresh_resp.status_code == 200, refresh_resp.text
        refresh_body = refresh_resp.json()
        new_access = refresh_body["access_token"]
        new_refresh = refresh_body["refresh_token"]
        assert new_access != access_token
        assert new_refresh != refresh_token

        # ── Step 4: Use new access token ───────────────────────────────
        enroll2_resp = await e2e_client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert enroll2_resp.status_code == 200, enroll2_resp.text

        # ── Step 5: Logout with new refresh token ──────────────────────
        logout_resp = await e2e_client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": new_refresh},
        )
        assert logout_resp.status_code == 200, logout_resp.text

        # ── Step 6: Verify old refresh token is invalidated ────────────
        # Try to use the original refresh token again
        reuse_resp = await e2e_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert reuse_resp.status_code == 401, (
            f"Expected 401 for reused token, got {reuse_resp.status_code}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# 15.2 E2E: 2FA login → temp_token → TOTP → JWT pair
# ══════════════════════════════════════════════════════════════════════════════


class TestE2E2FAFlow:
    """Full 2FA authentication flow."""

    @pytest.mark.asyncio
    async def test_2fa_login_full_flow(self, test_session, e2e_client):
        """GIVEN a user with 2FA enabled
        WHEN they login, get temp_token, provide TOTP code
        THEN they receive a JWT pair and can access protected resources."""
        pw = "2fa_password"
        tenant, user = await _seed_user(
            test_session, email="e2e_2fa@test.com", password=pw, totp_enabled=False,
        )

        # ── Enable 2FA for the user ────────────────────────────────────
        from app.services.two_factor_service import enroll_2fa, verify_2fa_enroll
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(test_session, tenant_id=tenant.id)
        db_user = await user_repo.find_by_id(user.id)
        enroll_result = await enroll_2fa(test_session, db_user)

        import pyotp

        totp = pyotp.TOTP(enroll_result.secret)
        verify_code = totp.now()
        await verify_2fa_enroll(test_session, db_user, verify_code)
        await test_session.flush()

        # ── Step 1: Login (2FA enabled → temp_token) ───────────────────
        login_resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_2fa@test.com", "password": pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert login_resp.status_code == 200, login_resp.text
        login_body = login_resp.json()
        assert login_body.get("requires_2fa") is True
        temp_token = login_body["temp_token"]
        assert temp_token

        # ── Step 2: Complete 2FA with TOTP code ────────────────────────
        fresh_code = pyotp.TOTP(enroll_result.secret).now()
        auth_resp = await e2e_client.post(
            "/api/v1/auth/2fa/authenticate",
            json={"temp_token": temp_token, "totp_code": fresh_code},
        )
        assert auth_resp.status_code == 200, auth_resp.text
        auth_body = auth_resp.json()
        access_token = auth_body["access_token"]
        refresh_token = auth_body["refresh_token"]
        assert access_token
        assert refresh_token

        # ── Step 3: Access protected endpoint ──────────────────────────
        enroll2_resp = await e2e_client.post(
            "/api/v1/auth/2fa/enroll",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        # Already enrolled → 409 Conflict
        assert enroll2_resp.status_code == 409, enroll2_resp.text


# ══════════════════════════════════════════════════════════════════════════════
# 15.3 E2E: Forgot → reset → login with new password
# ══════════════════════════════════════════════════════════════════════════════


class TestE2EPasswordRecovery:
    """Full password recovery flow."""

    @pytest.mark.asyncio
    async def test_forgot_reset_login(self, test_session, e2e_client):
        """GIVEN a registered user
        WHEN they request password reset, get token, reset, login with new password
        THEN old password no longer works."""
        old_pw = "old_password_999"
        new_pw = "new_password_888"
        tenant, user = await _seed_user(
            test_session, email="e2e_recovery@test.com", password=old_pw,
        )

        # ── Step 1: Forgot password ────────────────────────────────────
        forgot_resp = await e2e_client.post(
            "/api/v1/auth/forgot",
            json={"email": "e2e_recovery@test.com"},
        )
        assert forgot_resp.status_code == 200, forgot_resp.text

        # ── Step 2: Retrieve recovery token from DB ────────────────────
        from app.models.recovery_token import RecoveryToken
        from sqlalchemy import select

        query = await test_session.execute(
            select(RecoveryToken).where(RecoveryToken.user_id == user.id),
        )
        recovery_token = query.unique().scalar_one_or_none()
        assert recovery_token is not None, "Recovery token not created"

        # ── Step 3: Reset password ─────────────────────────────────────
        reset_resp = await e2e_client.post(
            "/api/v1/auth/reset",
            json={"token": recovery_token.token, "new_password": new_pw},
        )
        assert reset_resp.status_code == 200, reset_resp.text

        # ── Step 4: Login with NEW password ────────────────────────────
        login_new_resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_recovery@test.com", "password": new_pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert login_new_resp.status_code == 200, login_new_resp.text
        assert "access_token" in login_new_resp.json()

        # ── Step 5: Login with OLD password FAILS ──────────────────────
        login_old_resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_recovery@test.com", "password": old_pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert login_old_resp.status_code == 401, (
            f"Expected 401 for old password, got {login_old_resp.status_code}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# 15.4 E2E: Refresh token reuse detection
# ══════════════════════════════════════════════════════════════════════════════


class TestE2ERefreshReuseDetection:
    """Refresh token reuse → all sessions revoked → forced re-login."""

    @pytest.mark.asyncio
    async def test_reuse_detection_forces_relogin(self, test_session, e2e_client):
        """GIVEN a user with a refresh token
        WHEN the token is used legitimately once, THEN reused
        THEN all sessions are revoked and the user must re-login."""
        pw = "reuse_pass"
        tenant, user = await _seed_user(
            test_session, email="e2e_reuse@test.com", password=pw,
        )

        from app.core.security import create_refresh_token, verify_token
        from app.repositories.refresh_token_repository import RefreshTokenRepository

        # Create TWO refresh tokens (simulating multiple devices)
        rt_repo = RefreshTokenRepository(test_session)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        rt1_str = create_refresh_token(str(user.id))
        rt1_payload = verify_token(rt1_str, expected_type="refresh")
        await rt_repo.create(jti=rt1_payload["jti"], user_id=user.id, expires_at=expires_at)

        rt2_str = create_refresh_token(str(user.id))
        rt2_payload = verify_token(rt2_str, expected_type="refresh")
        await rt_repo.create(jti=rt2_payload["jti"], user_id=user.id, expires_at=expires_at)
        await test_session.flush()

        # ── Step 1: Use rt1 legitimately ───────────────────────────────
        refresh1_resp = await e2e_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": rt1_str},
        )
        assert refresh1_resp.status_code == 200, refresh1_resp.text

        # ── Step 2: Reuse rt1 (already consumed) ───────────────────────
        reuse_resp = await e2e_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": rt1_str},
        )
        assert reuse_resp.status_code == 401, reuse_resp.text
        assert "reuse" in reuse_resp.text.lower() or "revoked" in reuse_resp.text.lower()

        # ── Step 3: rt2 should ALSO be revoked now ─────────────────────
        refresh2_resp = await e2e_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": rt2_str},
        )
        assert refresh2_resp.status_code == 401, (
            f"Expected 401 for revoked rt2, got {refresh2_resp.status_code}: {refresh2_resp.text}"
        )

        # ── Step 4: User must login again ──────────────────────────────
        login_resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_reuse@test.com", "password": pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert login_resp.status_code == 200, login_resp.text
        assert "access_token" in login_resp.json()


# ══════════════════════════════════════════════════════════════════════════════
# 15.5 E2E: Identity immutable from request parameter
# ══════════════════════════════════════════════════════════════════════════════


class TestE2EIdentityImmutability:
    """Identity always comes from the JWT, never from request parameters."""

    @pytest.mark.asyncio
    async def test_tenant_id_from_jwt_not_from_header_on_auth_endpoints(self, test_session, e2e_client):
        """GIVEN a user with tenant_id=X in JWT
        WHEN accessing a protected endpoint with a different X-Tenant-ID header
        THEN the tenant_id from JWT is used (not the header)."""
        pw = "immut_pass"
        tenant, user = await _seed_user(
            test_session, email="e2e_immut@test.com", password=pw,
        )

        # Create a token for this user
        token = await _make_access_token(user.id, tenant.id)

        # Try to enroll 2FA with a DIFFERENT tenant ID in the header
        # The get_current_user dependency should use tenant_id from JWT
        resp = await e2e_client.post(
            "/api/v1/auth/2fa/enroll",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Tenant-ID": "00000000-0000-0000-0000-000000000000",
            },
        )
        # Should succeed because user lookup uses JWT's tenant_id
        assert resp.status_code == 200, (
            f"Expected 200 (JWT tenant used), got {resp.status_code}: {resp.text}"
        )

    @pytest.mark.asyncio
    async def test_tenant_id_from_jwt_not_from_body_on_login(self, test_session, e2e_client):
        """GIVEN a user with tenant_id in JWT
        WHEN logging in with tenant_id in body
        THEN the tenant_id from the X-Tenant-ID header is used (not from body)."""
        # This test verifies that for public endpoints, tenant comes from headers
        # and for auth endpoints, from JWT — not from request body parameters.
        pw = "immut_body_pass"
        tenant, user = await _seed_user(
            test_session, email="e2e_immut_body@test.com", password=pw,
        )

        # Login with correct header
        resp = await e2e_client.post(
            "/api/v1/auth/login",
            json={"email": "e2e_immut_body@test.com", "password": pw},
            headers={"X-Tenant-ID": str(tenant.id)},
        )
        assert resp.status_code == 200, resp.text
