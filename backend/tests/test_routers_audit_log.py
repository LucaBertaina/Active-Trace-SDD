"""Integration tests for audit log consulta router — GET /api/v1/audit-log.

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
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.permiso import Permiso  # noqa: F401
from app.models.rol import Rol  # noqa: F401
from app.models.rol_permiso import RolPermiso  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401

from app.schemas.auth import CurrentUser


# ══════════════════════════════════════════════════════════════════════════════
# Shared fixtures and helpers
# ══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def test_app():
    """Create a full app instance with the audit-log router wired."""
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
    """Seed tenant, admin user, permissions, and audit log entries.

    Returns:
        dict with keys: ``tenant_id``, ``admin_user_id``, ``target_user_id``,
        ``audit_ids`` (list of 3 audit entry UUIDs).
    """
    tenant = Tenant(name="Test Tenant", slug="test-tenant-audit-log")
    session.add(tenant)

    coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador")
    session.add(coord_role)

    profe_role = Rol(nombre="PROFESOR", descripcion="Profesor")
    session.add(profe_role)
    await session.flush()

    # Create auditoria:consultar permission
    perm_aud = Permiso(
        codigo="auditoria:consultar",
        modulo="auditoria",
        accion="consultar",
        descripcion="Consultar auditoría",
    )
    session.add(perm_aud)
    await session.flush()

    # Assign to COORDINADOR
    session.add(
        RolPermiso(rol_id=coord_role.id, permiso_id=perm_aud.id, alcance="global")
    )
    await session.flush()

    # Create admin user for the actor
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

    # Create a target user (for impersonated_id)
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

    # Create 3 audit log entries with different actions
    audit_ids = []
    for i, accion in enumerate(["LOGIN", "LOGOUT", "CALIFICACIONES_IMPORTAR"]):
        entry = AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            actor_id=admin_user.id,
            accion=accion,
            detalle={"order": i},
            filas_afectadas=i * 10,
            ip="127.0.0.1",
        )
        session.add(entry)
        audit_ids.append(entry.id)

    await session.flush()

    return {
        "tenant_id": tenant.id,
        "admin_user_id": admin_user.id,
        "target_user_id": target_user.id,
        "audit_ids": audit_ids,
        "coord_role_id": coord_role.id,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Group 6 — Router Consulta Audit Log (RED)
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditLogListar:
    """Tests for GET /api/v1/audit-log."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_sin_filtros(self, test_app, test_session):
        """GIVEN audit log entries in the database
        WHEN GET /api/v1/audit-log is called
        THEN 200 is returned with paginated results ordered by fecha DESC.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/audit-log")

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 3
        assert body["limit"] == 50
        assert body["offset"] == 0
        assert len(body["items"]) == 3

        # Items should be ordered by fecha_hora DESC
        # Since we inserted in order LOGIN, LOGOUT, CALIFICACIONES_IMPORTAR,
        # and they all have the same fecha_hora (inserted within same transaction
        # with server_default), we just check they exist and have correct shape.
        acciones = [item["accion"] for item in body["items"]]
        assert "LOGIN" in acciones
        assert "LOGOUT" in acciones
        assert "CALIFICACIONES_IMPORTAR" in acciones

        # Verify response schema
        first = body["items"][0]
        assert "id" in first
        assert "fecha_hora" in first
        assert "actor_id" in first
        assert "accion" in first
        assert "ip" in first
        assert "tenant_id" not in first  # Should NOT expose tenant_id

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtrar_por_accion(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/audit-log?accion=LOGIN
        THEN only entries with that action are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/audit-log", params={"accion": "LOGIN"})

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 1
        assert len(body["items"]) == 1
        assert body["items"][0]["accion"] == "LOGIN"

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtrar_por_actor(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/audit-log?actor_id=...
        THEN only entries for that actor are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"actor_id": str(data["admin_user_id"])},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 3
        assert len(body["items"]) == 3
        for item in body["items"]:
            assert item["actor_id"] == str(data["admin_user_id"])

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtrar_por_fechas(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/audit-log with desde/hasta params
        THEN entries within the date range are returned.
        """
        from app.core.dependencies import get_current_user, get_db
        from datetime import datetime, timezone

        data = await _seed_data(test_session)

        # Add an entry with a known date in the past
        old_entry = AuditLog(
            id=uuid.uuid4(),
            tenant_id=data["tenant_id"],
            actor_id=data["admin_user_id"],
            accion="OLD_ACTION",
            fecha_hora=datetime(2020, 1, 1, tzinfo=timezone.utc),
            ip="127.0.0.1",
        )
        test_session.add(old_entry)
        await test_session.flush()

        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Filter from 2021 onwards — should exclude OLD_ACTION
            response = await client.get(
                "/api/v1/audit-log",
                params={"desde": "2021-01-01T00:00:00Z"},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 3  # OLD_ACTION excluded
        acciones = {item["accion"] for item in body["items"]}
        assert "OLD_ACTION" not in acciones

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_sin_permiso(self, test_app, test_session):
        """GIVEN a user without auditoria:consultar
        WHEN GET /api/v1/audit-log
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user = _make_user(
            roles=["PROFESOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/audit-log")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_aislamiento(self, test_app, test_session):
        """GIVEN audit entries for two tenants
        WHEN tenant A requests audit-log
        THEN only tenant A's entries are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)

        # Create a second tenant with its own audit entry
        tenant_b = Tenant(name="Tenant B", slug="tenant-b-audit")
        test_session.add(tenant_b)
        await test_session.flush()

        user_b = User(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            email="admin_b@test.com",
            email_hash="admin_b_hash",
            password_hash="dummy",
            nombre="AdminB",
            apellidos="User",
            roles=["ADMIN"],
            estado="ACTIVO",
        )
        test_session.add(user_b)
        await test_session.flush()

        entry_b = AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            actor_id=user_b.id,
            accion="TENANT_B_ACTION",
            ip="127.0.0.1",
        )
        test_session.add(entry_b)
        await test_session.flush()

        # Query as tenant A user
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/audit-log")

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 3  # Only tenant A's 3 entries
        acciones = {item["accion"] for item in body["items"]}
        assert "TENANT_B_ACTION" not in acciones

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_paginacion_maximo(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/audit-log?limit=2000
        THEN limit is capped to 1000.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_data(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["admin_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"limit": 2000, "offset": 0},
            )

        assert response.status_code == 200
        body = response.json()
        # The limit returned should be capped at 1000
        assert body["limit"] == 1000
        assert body["items"] is not None

        test_app.dependency_overrides.clear()
