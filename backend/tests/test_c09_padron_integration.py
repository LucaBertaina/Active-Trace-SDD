"""Integration smoke tests for padron router — E2E via AsyncClient.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Uses ``httpx.AsyncClient`` (not ``TestClient``) to avoid event loop
conflicts with async DB fixtures.

Covered:
  - 10.8: Integration smoke tests — list_versions, vaciar
"""

from __future__ import annotations

import uuid
from datetime import date

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request as StarletteRequest

# Import models so Base.metadata registers their tables for DDL setup
import app.models.padron  # noqa: F401, E402  # noqa: F401, E402
from app.models.asignacion import Asignacion
from app.models.cohorte import Cohorte
from app.models.materia import Materia
from app.models.rol import Rol
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.auth import CurrentUser

# ══════════════════════════════════════════════════════════════════════════════
# Shared identifiers
# ══════════════════════════════════════════════════════════════════════════════

TENANT_ID = uuid.uuid4()
MATERIA_A_ID = uuid.uuid4()
COHORTE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()

# ══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def test_app():
    """Create a minimal app instance with the padron router wired.

    Uses ``FastAPI()`` (NOT ``create_app()``) to avoid the production
    lifespan handler that calls ``engine.dispose()`` on shutdown —
    that would destroy the shared async engine for all subsequent tests.
    """
    from fastapi import FastAPI
    from app.api.v1.routers import padron as padron_module
    from app.core.dependencies import get_db

    app = FastAPI(title="activia-trace test", version="0.0.0")
    app.include_router(padron_module.router, prefix="/api/v1")

    original_build = padron_module._build_service

    def _build_service_override(
        request: StarletteRequest,
        db: AsyncSession = Depends(get_db),
    ):
        request.state.tenant_id = TENANT_ID
        request.state.current_user = {"id": USER_ID}
        request.state.db_session = db
        return original_build(request, db)

    app.dependency_overrides[padron_module._build_service] = _build_service_override

    return app


def _make_user() -> CurrentUser:
    """Create a CurrentUser with 'calificaciones:importar' role."""
    return CurrentUser(
        id=USER_ID,
        tenant_id=TENANT_ID,
        roles=["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


async def _seed_tenant(session):
    t = Tenant(id=TENANT_ID, name="Test Tenant", slug="test-tenant")
    session.add(t)
    await session.flush()


async def _seed_materia(session):
    m = Materia(id=MATERIA_A_ID, tenant_id=TENANT_ID, nombre="Test Materia", codigo="TST")
    session.add(m)
    await session.flush()


async def _seed_cohorte(session):
    from app.models.carrera import Carrera

    c = Carrera(tenant_id=TENANT_ID, nombre="Test Carrera", codigo="TST")
    session.add(c)
    await session.flush()

    coh = Cohorte(
        id=COHORTE_ID,
        tenant_id=TENANT_ID,
        nombre="2026",
        anio=2026,
        vig_desde=date(2026, 1, 1),
        carrera_id=c.id,
    )
    session.add(coh)
    await session.flush()


async def _seed_user(session):
    from app.core.security import encrypt_value, hash_email

    u = User(
        id=USER_ID,
        tenant_id=TENANT_ID,
        email=encrypt_value("admin@test.com"),
        email_hash=hash_email("admin@test.com"),
        password_hash="argon2placeholder",
        nombre="Admin",
        apellidos="Test",
    )
    session.add(u)
    await session.flush()


async def _seed_permiso_calificaciones(session, rol_id):
    """Seed the ``calificaciones:importar`` permission and link it to a rol."""
    from app.models.permiso import Permiso
    from app.models.rol_permiso import RolPermiso

    p = Permiso(
        codigo="calificaciones:importar",
        modulo="calificaciones",
        accion="importar",
        descripcion="Importar calificaciones",
    )
    session.add(p)
    await session.flush()

    rp = RolPermiso(rol_id=rol_id, permiso_id=p.id, alcance="global")
    session.add(rp)
    await session.flush()


async def _seed_asignacion(session):
    rol = Rol(nombre="INTEGRATION_TEST", descripcion="Integration test role")
    session.add(rol)
    await session.flush()

    await _seed_permiso_calificaciones(session, rol.id)

    a = Asignacion(
        usuario_id=USER_ID,
        rol_id=rol.id,
        materia_id=MATERIA_A_ID,
        tenant_id=TENANT_ID,
        desde=date(2026, 1, 1),
        comisiones=[],
    )
    session.add(a)
    await session.flush()


async def _seed_version(session, cargado_por=None):
    from app.models.padron import VersionPadron

    v = VersionPadron(
        materia_id=MATERIA_A_ID,
        cohorte_id=COHORTE_ID,
        activa=True,
        cargado_por=cargado_por or USER_ID,
        tenant_id=TENANT_ID,
    )
    session.add(v)
    await session.flush()
    return v


# ══════════════════════════════════════════════════════════════════════════════
# 10.8 — Integration smoke tests
# ══════════════════════════════════════════════════════════════════════════════


class TestPadronIntegration:
    """E2E smoke tests for the padron router."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_versions_empty(self, test_app, test_session):
        """GET /padron/versiones returns empty list when no versions exist."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_tenant(test_session)
        await _seed_materia(test_session)
        await _seed_user(test_session)
        await _seed_asignacion(test_session)

        user = _make_user()
        test_app.dependency_overrides[get_current_user] = lambda: user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/padron/versiones",
                params={"materia_id": str(MATERIA_A_ID)},
            )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_versions_with_data(self, test_app, test_session):
        """GET /padron/versiones returns seeded versions."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_tenant(test_session)
        await _seed_materia(test_session)
        await _seed_cohorte(test_session)
        await _seed_user(test_session)
        await _seed_asignacion(test_session)
        v = await _seed_version(test_session)

        user = _make_user()
        test_app.dependency_overrides[get_current_user] = lambda: user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/padron/versiones",
                params={"materia_id": str(MATERIA_A_ID)},
            )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["id"] == str(v.id)
        assert data[0]["materia_id"] == str(MATERIA_A_ID)
        assert data[0]["activa"] is True

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_vaciar_materia_without_confirm_returns_400(self, test_app, test_session):
        """DELETE /padron/materia/{id}/vaciar without confirm=TRUE returns 400."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_tenant(test_session)
        await _seed_materia(test_session)
        await _seed_user(test_session)
        await _seed_asignacion(test_session)

        user = _make_user()
        test_app.dependency_overrides[get_current_user] = lambda: user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.delete(
                f"/api/v1/padron/materia/{MATERIA_A_ID}/vaciar",
                params={"confirm": False},
            )

        assert response.status_code == 400

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_vaciar_materia_success(self, test_app, test_session):
        """DELETE /padron/materia/{id}/vaciar soft-deletes versions and returns count."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_tenant(test_session)
        await _seed_materia(test_session)
        await _seed_cohorte(test_session)
        await _seed_user(test_session)
        await _seed_asignacion(test_session)
        await _seed_version(test_session)
        await _seed_version(test_session)

        user = _make_user()
        test_app.dependency_overrides[get_current_user] = lambda: user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.delete(
                f"/api/v1/padron/materia/{MATERIA_A_ID}/vaciar",
                params={"confirm": True},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["versiones_afectadas"] == 2
        assert data["materia_id"] == str(MATERIA_A_ID)

        # Verify soft-delete happened
        from sqlalchemy import select

        from app.models.padron import VersionPadron

        stmt = select(VersionPadron).where(
            VersionPadron.materia_id == MATERIA_A_ID,
            VersionPadron.deleted_at.is_not(None),
        )
        result = await test_session.execute(stmt)
        deleted = result.unique().scalars().all()
        assert len(deleted) == 2

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_vaciar_requires_auth(self, test_app, test_session):
        """DELETE /padron/materia/{id}/vaciar returns 401 without auth."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.delete(
                f"/api/v1/padron/materia/{MATERIA_A_ID}/vaciar",
                params={"confirm": True},
            )

        assert response.status_code == 401

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_versions_returns_403_when_no_scope(self, test_app, test_session):
        """GET /padron/versiones returns 403 when user has no scope on the materia.

        Seeds tenant + user + materia but NO asignacion for that materia,
        so ``_check_materia_scope`` raises 403.
        """
        from app.core.dependencies import get_current_user, get_db

        await _seed_tenant(test_session)
        await _seed_materia(test_session)
        await _seed_user(test_session)
        # Intentionally NOT seeding an Asignacion — user has no scope

        user = _make_user()
        test_app.dependency_overrides[get_current_user] = lambda: user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/padron/versiones",
                params={"materia_id": str(MATERIA_A_ID)},
            )

        assert response.status_code == 403

        test_app.dependency_overrides.clear()
