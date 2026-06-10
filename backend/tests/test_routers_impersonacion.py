"""Integration tests for impersonación router — POST /iniciar, POST /finalizar, GET /activo.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

All tests use a real database with seed data and a test app with dependency
overrides for authentication. Uses ``AsyncClient`` to avoid event loop
conflicts between ``TestClient`` and async DB fixtures.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

# Import models so Base.metadata registers their tables for DDL setup
from app.models.permiso import Permiso  # noqa: F401
from app.models.rol import Rol  # noqa: F401
from app.models.rol_permiso import RolPermiso  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401

from app.schemas.auth import CurrentUser


# ══════════════════════════════════════════════════════════════════════════════
# Shared fixtures and helpers
# ══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def test_app():
    """Create a full app instance with the impersonación router wired."""
    from app.main import create_app

    app = create_app()
    return app


def _make_user(
    roles: list[str] | None = None,
    user_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
) -> CurrentUser:
    """Create a CurrentUser for testing."""
    return CurrentUser(
        id=user_id or uuid.uuid4(),
        tenant_id=tenant_id or uuid.uuid4(),
        roles=roles or ["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


async def _seed_data(session) -> dict:
    """Seed tenant, roles, permissions, a target user, and an admin user.

    Returns:
        dict with keys: ``admin_user_id``, ``target_user_id``, ``tenant_id``,
        ``permiso_impersonacion_id``, ``impersonacion_usar`` (permiso codigo).
    """
    tenant = Tenant(name="Test Tenant", slug="test-tenant-impersonacion")
    session.add(tenant)
    await session.flush()

    admin_role = Rol(nombre="ADMIN", descripcion="Administrador")
    session.add(admin_role)

    coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador")
    session.add(coord_role)

    profe_role = Rol(nombre="PROFESOR", descripcion="Profesor")
    session.add(profe_role)
    await session.flush()

    # Create the impersonacion:usar permission
    perm_imp = Permiso(
        codigo="impersonacion:usar",
        modulo="impersonacion",
        accion="usar",
        descripcion="Usar impersonación",
    )
    session.add(perm_imp)
    await session.flush()

    # Assign impersonacion:usar to ADMIN only
    session.add(
        RolPermiso(rol_id=admin_role.id, permiso_id=perm_imp.id, alcance="global")
    )
    await session.flush()

    # Create an admin user (actor) with a known ID
    admin_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email="admin@test.com",
        email_hash="admin_hash",
        password_hash="dummy",
        nombre="Admin",
        apellidos="User",
        roles=["ADMIN"],
        estado="ACTIVO",
    )
    session.add(admin_user)
    await session.flush()

    # Create a target user to impersonate
    target_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email="target@test.com",
        email_hash="target_hash",
        password_hash="dummy",
        nombre="Target",
        apellidos="User",
        roles=["PROFESOR"],
        estado="ACTIVO",
    )
    session.add(target_user)
    await session.flush()

    return {
        "tenant_id": tenant.id,
        "admin_user_id": admin_user.id,
        "target_user_id": target_user.id,
        "permiso_impersonacion_id": perm_imp.id,
        "impersonacion_usar": "impersonacion:usar",
    }


# ══════════════════════════════════════════════════════════════════════════════
# Group 5 — Router Impersonación (RED)
# ══════════════════════════════════════════════════════════════════════════════


class TestImpersonacionIniciar:
    """Tests for POST /api/v1/impersonacion/iniciar."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_exitoso(self, test_app, test_session):
        """GIVEN an authenticated ADMIN with impersonacion:usar permission
        WHEN POST /api/v1/impersonacion/iniciar with a valid target user
        THEN 200 is returned and an audit entry is created.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(data["target_user_id"])},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["detail"] == "Impersonación iniciada"
        assert body["impersonado_id"] == str(data["target_user_id"])

        # An audit entry should have been created
        from app.models.audit_log import AuditLog
        from sqlalchemy import select, update

        result = await test_session.execute(
            select(AuditLog).where(
                AuditLog.accion == "IMPERSONACION_INICIAR",
                AuditLog.actor_id == admin_user.id,
            )
        )
        audit_entry = result.scalars().first()
        assert audit_entry is not None
        assert audit_entry.impersonado_id == data["target_user_id"]
        assert audit_entry.tenant_id == data["tenant_id"]

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_sin_permiso(self, test_app, test_session):
        """GIVEN a user without impersonacion:usar permission
        WHEN POST /api/v1/impersonacion/iniciar
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user_no_perm = _make_user(
            roles=["PROFESOR"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user_no_perm

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(data["target_user_id"])},
            )

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_usuario_inexistente(self, test_app, test_session):
        """GIVEN an ADMIN with permission
        WHEN POST /api/v1/impersonacion/iniciar with a non-existent user
        THEN 404 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(uuid.uuid4())},
            )

        assert response.status_code == 404
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_usuario_inactivo(self, test_app, test_session):
        """GIVEN an ADMIN with permission
        WHEN POST /api/v1/impersonacion/iniciar with an inactive user
        THEN 400 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)

        # Update target user to be inactive
        from sqlalchemy import update

        await test_session.execute(
            update(User)
            .where(User.id == data["target_user_id"])
            .values(estado="INACTIVO")
        )
        await test_session.flush()

        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(data["target_user_id"])},
            )

        assert response.status_code == 400
        body = response.json()
        assert "inactivo" in body["detail"].lower()
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_auto_impersonacion(self, test_app, test_session):
        """GIVEN an ADMIN with permission
        WHEN POST /api/v1/impersonacion/iniciar with own user_id
        THEN 400 is returned (cannot impersonate self).
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(admin_user.id)},
            )

        assert response.status_code == 400
        body = response.json()
        assert "ti mismo" in body["detail"].lower()
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_iniciar_cross_tenant(self, test_app, test_session):
        """GIVEN an ADMIN with permission
        WHEN POST /api/v1/impersonacion/iniciar with a user from another tenant
        THEN 404 is returned (user not visible).
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)

        # Create a user from a different tenant
        other_tenant = Tenant(name="Other Tenant", slug="other-tenant-imp")
        test_session.add(other_tenant)
        await test_session.flush()

        other_user = User(
            id=uuid.uuid4(),
            tenant_id=other_tenant.id,
            email="other@test.com",
            email_hash="other_hash",
            password_hash="dummy",
            nombre="Other",
            apellidos="User",
            roles=["PROFESOR"],
            estado="ACTIVO",
        )
        test_session.add(other_user)
        await test_session.flush()

        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(other_user.id)},
            )

        assert response.status_code == 404
        test_app.dependency_overrides.clear()


class TestImpersonacionFinalizar:
    """Tests for POST /api/v1/impersonacion/finalizar."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_finalizar_exitoso(self, test_app, test_session):
        """GIVEN an active impersonation session
        WHEN POST /api/v1/impersonacion/finalizar
        THEN 200 is returned, impersonation is cleared, and audit entry is created.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # First start impersonation
            start_resp = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(data["target_user_id"])},
            )
            assert start_resp.status_code == 200

            # Then finish it
            finish_resp = await client.post("/api/v1/impersonacion/finalizar")
            assert finish_resp.status_code == 200
            finish_body = finish_resp.json()
            assert "finalizada" in finish_body["detail"].lower()

        # An audit entry should have been created for the finalization
        from app.models.audit_log import AuditLog
        from sqlalchemy import select

        result = await test_session.execute(
            select(AuditLog).where(
                AuditLog.accion == "IMPERSONACION_FINALIZAR",
                AuditLog.actor_id == admin_user.id,
            )
        )
        audit_entry = result.scalars().first()
        assert audit_entry is not None
        assert audit_entry.impersonado_id == data["target_user_id"]

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_finalizar_sin_sesion_activa(self, test_app, test_session):
        """GIVEN no active impersonation session
        WHEN POST /api/v1/impersonacion/finalizar
        THEN 400 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # No impersonation started — just try to finalize
            response = await client.post("/api/v1/impersonacion/finalizar")
        assert response.status_code == 400
        test_app.dependency_overrides.clear()


class TestImpersonacionActivo:
    """Tests for GET /api/v1/impersonacion/activo."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_activo_con_sesion(self, test_app, test_session):
        """GIVEN an active impersonation session
        WHEN GET /api/v1/impersonacion/activo
        THEN 200 is returned with impersonation details.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Start impersonation first
            start_resp = await client.post(
                "/api/v1/impersonacion/iniciar",
                json={"usuario_id": str(data["target_user_id"])},
            )
            assert start_resp.status_code == 200

            # Check status
            resp = await client.get("/api/v1/impersonacion/activo")
            assert resp.status_code == 200
            body = resp.json()
            assert body["activo"] is True
            assert body["impersonado_id"] == str(data["target_user_id"])
            assert body["actor_id"] == str(admin_user.id)

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_activo_sin_sesion(self, test_app, test_session):
        """GIVEN no active impersonation session
        WHEN GET /api/v1/impersonacion/activo
        THEN 200 is returned with activo=False.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        admin_user = _make_user(
            roles=["ADMIN"],
            tenant_id=data["tenant_id"],
            user_id=data["admin_user_id"],
        )

        async def _override_current_user():
            return admin_user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/impersonacion/activo")
        assert resp.status_code == 200
        body = resp.json()
        assert body["activo"] is False
        assert body["impersonado_id"] is None
        test_app.dependency_overrides.clear()
