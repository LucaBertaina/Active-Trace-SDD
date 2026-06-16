"""Tests for C-20 API endpoints: perfil and inbox.

Tests authentication, permission checks, field validation,
and business logic through the HTTP layer.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.main import create_app
from app.models.tenant import Tenant
from app.models.user import User
from app.models.enums import EstadoUsuario
from app.models.permiso import Permiso
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso
from app.core.security import hash_email, encrypt_value, hash_password
from app.schemas.auth import CurrentUser

TENANT_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


@pytest.fixture
def app(test_session: AsyncSession):
    """Create a fresh FastAPI app with test DB overrides."""
    application = create_app()

    # Override get_db
    async def _override_get_db():
        yield test_session

    application.dependency_overrides[get_db] = _override_get_db
    return application


async def _seed_all(
    session: AsyncSession,
    with_perfil_perm: bool = True,
    with_mensajeria_perm: bool = True,
) -> CurrentUser:
    """Seed tenant, user, roles, and permissions for API tests."""
    tenant = Tenant(id=TENANT_ID, name="Test", slug=f"test-{TENANT_ID.hex[:8]}")
    session.add(tenant)

    user = User(
        id=USER_ID,
        tenant_id=TENANT_ID,
        email=encrypt_value("user@test.com"),
        email_hash=hash_email("user@test.com"),
        password_hash=hash_password("testpass"),
        nombre="Test",
        apellidos="User",
        estado=EstadoUsuario.ACTIVO,
        cbu=encrypt_value("0000003100000000000001"),
        cuil=encrypt_value("20-12345678-9"),
        dni=encrypt_value("12345678"),
    )
    session.add(user)

    # Seed role + permissions
    rol = Rol(nombre="TEST_ROLE", descripcion="Test role")
    session.add(rol)

    if with_perfil_perm:
        perm_ver = Permiso(codigo="perfil:ver", modulo="perfil", accion="ver", descripcion="Ver perfil")
        session.add(perm_ver)
        await session.flush()
        session.add(RolPermiso(rol_id=rol.id, permiso_id=perm_ver.id, alcance="global"))

        perm_editar = Permiso(codigo="perfil:editar", modulo="perfil", accion="editar", descripcion="Editar perfil")
        session.add(perm_editar)
        await session.flush()
        session.add(RolPermiso(rol_id=rol.id, permiso_id=perm_editar.id, alcance="global"))

    if with_mensajeria_perm:
        perm_mv = Permiso(codigo="mensajeria:ver", modulo="mensajeria", accion="ver", descripcion="Ver mensajes")
        session.add(perm_mv)
        await session.flush()
        session.add(RolPermiso(rol_id=rol.id, permiso_id=perm_mv.id, alcance="global"))

        perm_me = Permiso(codigo="mensajeria:enviar", modulo="mensajeria", accion="enviar", descripcion="Enviar mensajes")
        session.add(perm_me)
        await session.flush()
        session.add(RolPermiso(rol_id=rol.id, permiso_id=perm_me.id, alcance="global"))

    await session.flush()

    return CurrentUser(
        id=USER_ID,
        tenant_id=TENANT_ID,
        roles=["TEST_ROLE"],
        email="user@test.com",
        nombre="Test",
        apellidos="User",
    )


@pytest.mark.asyncio
async def test_perfil_get_returns_user_data(
    test_session: AsyncSession, app,
) -> None:
    """Test GET /api/v1/perfil returns user profile."""
    current_user = await _seed_all(test_session)

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/perfil/")

    assert resp.status_code == 200
    data = resp.json()
    assert data["nombre"] == "Test"
    assert data["apellidos"] == "User"
    # PII should be decrypted
    assert data["dni"] == "12345678"
    assert data["cuil"] == "20-12345678-9"
    assert data["cbu"] == "0000003100000000000001"


@pytest.mark.asyncio
async def test_perfil_get_requires_auth(
    test_session: AsyncSession, app,
) -> None:
    """Test GET /api/v1/perfil returns 401 without auth."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/perfil/")

    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_perfil_get_requires_permission(
    test_session: AsyncSession, app,
) -> None:
    """Test GET /api/v1/perfil returns 403 without perfil:ver."""
    # Seed WITHOUT perfil permissions
    current_user = await _seed_all(test_session, with_perfil_perm=False, with_mensajeria_perm=False)

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/perfil/")

    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_perfil_put_updates_fields(
    test_session: AsyncSession, app,
) -> None:
    """Test PUT /api/v1/perfil updates editable fields."""
    current_user = await _seed_all(test_session)

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.put("/api/v1/perfil/", json={
            "nombre": "Updated",
            "banco": "Banco Nación",
        })

    assert resp.status_code == 200
    data = resp.json()
    assert data["nombre"] == "Updated"
    assert data["banco"] == "Banco Nación"


@pytest.mark.asyncio
async def test_perfil_put_rejects_extra_fields(
    test_session: AsyncSession, app,
) -> None:
    """Test PUT /api/v1/perfil returns 422 for unknown fields."""
    current_user = await _seed_all(test_session)

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.put("/api/v1/perfil/", json={
            "campo_inventado": "valor",
        })

    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_inbox_list_hilos(
    test_session: AsyncSession, app,
) -> None:
    """Test GET /api/v1/inbox returns threads list."""
    current_user = await _seed_all(test_session)

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/inbox/")

    assert resp.status_code == 200
    assert resp.json() == []  # empty inbox


@pytest.mark.asyncio
async def test_inbox_create_hilo(
    test_session: AsyncSession, app,
) -> None:
    """Test POST /api/v1/inbox creates a new thread."""
    current_user = await _seed_all(test_session)

    # Need another valid user as participant
    other_user = User(
        id=uuid.uuid4(),
        tenant_id=TENANT_ID,
        email=encrypt_value("other@test.com"),
        email_hash=hash_email("other@test.com"),
        password_hash=hash_password("testpass"),
        nombre="Other",
        apellidos="User",
        estado=EstadoUsuario.ACTIVO,
    )
    test_session.add(other_user)
    await test_session.flush()

    async def _override_current_user():
        return current_user

    app.dependency_overrides[get_current_user] = _override_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/inbox/", json={
            "asunto": "Test thread",
            "participantes": [str(other_user.id)],
            "contenido": "Hello!",
        })

    assert resp.status_code == 201
    data = resp.json()
    assert data["asunto"] == "Test thread"
    assert str(current_user.id) in data["participantes"]


@pytest.mark.asyncio
async def test_inbox_create_requires_auth(
    test_session: AsyncSession, app,
) -> None:
    """Test POST /api/v1/inbox returns 401 without auth."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/inbox/", json={
            "asunto": "Test",
            "participantes": [str(uuid.uuid4())],
            "contenido": "Hello",
        })

    assert resp.status_code == 401
