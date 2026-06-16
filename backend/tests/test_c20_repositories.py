"""Tests for C-20 repositories: HiloMensajeRepository and MensajeRepository.

Tests JSONB participant filtering, CRUD, and mark-as-read operations.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hilo_mensaje import HiloMensaje
from app.models.mensaje import Mensaje
from app.models.tenant import Tenant
from app.models.user import User
from app.models.enums import EstadoUsuario
from app.core.security import hash_email, encrypt_value, hash_password
from app.repositories.hilo_mensaje_repository import HiloMensajeRepository
from app.repositories.mensaje_repository import MensajeRepository


TENANT_ID = uuid.uuid4()


@pytest.fixture
def hilo_repo(test_session: AsyncSession) -> HiloMensajeRepository:
    return HiloMensajeRepository(test_session, tenant_id=TENANT_ID)


@pytest.fixture
def msg_repo(test_session: AsyncSession) -> MensajeRepository:
    return MensajeRepository(test_session, tenant_id=TENANT_ID)


async def _seed_tenant_and_users(session: AsyncSession) -> tuple[Tenant, User, User]:
    """Seed a tenant and two users for testing."""
    tenant = Tenant(id=TENANT_ID, name="Test Tenant", slug=f"test-{TENANT_ID.hex[:8]}")
    session.add(tenant)

    user1 = User(
        tenant_id=TENANT_ID,
        email=encrypt_value("user1@test.com"),
        email_hash=hash_email("user1@test.com"),
        password_hash=hash_password("testpass"),
        nombre="User",
        apellidos="One",
        estado=EstadoUsuario.ACTIVO,
    )
    session.add(user1)

    user2 = User(
        tenant_id=TENANT_ID,
        email=encrypt_value("user2@test.com"),
        email_hash=hash_email("user2@test.com"),
        password_hash=hash_password("testpass"),
        nombre="User",
        apellidos="Two",
        estado=EstadoUsuario.ACTIVO,
    )
    session.add(user2)

    await session.flush()
    return tenant, user1, user2


@pytest.mark.asyncio
async def test_hilo_repo_create(test_session: AsyncSession, hilo_repo: HiloMensajeRepository) -> None:
    """Test creating a HiloMensaje via repository."""
    await _seed_tenant_and_users(test_session)
    pid = uuid.uuid4()

    hilo = HiloMensaje(
        tenant_id=TENANT_ID,
        asunto="Test thread",
        participantes=[pid],
    )
    created = await hilo_repo.create(hilo)

    assert created.id is not None
    assert created.asunto == "Test thread"
    assert pid in created.participantes


@pytest.mark.asyncio
async def test_hilo_repo_list_by_participant(
    test_session: AsyncSession, hilo_repo: HiloMensajeRepository,
) -> None:
    """Test listing threads by participant UUID."""
    await _seed_tenant_and_users(test_session)
    pid1 = uuid.uuid4()
    pid2 = uuid.uuid4()

    hilo1 = HiloMensaje(tenant_id=TENANT_ID, asunto="Hilo 1", participantes=[pid1])
    hilo2 = HiloMensaje(tenant_id=TENANT_ID, asunto="Hilo 2", participantes=[pid1, pid2])
    hilo3 = HiloMensaje(tenant_id=TENANT_ID, asunto="Hilo 3", participantes=[pid2])
    test_session.add_all([hilo1, hilo2, hilo3])
    await test_session.flush()

    # pid1 should see hilo1 and hilo2
    result = await hilo_repo.list_by_participant(pid1)
    assert len(result) == 2
    asuntos = {h.asunto for h in result}
    assert "Hilo 1" in asuntos
    assert "Hilo 2" in asuntos

    # pid2 should see hilo2 and hilo3
    result2 = await hilo_repo.list_by_participant(pid2)
    assert len(result2) == 2


@pytest.mark.asyncio
async def test_hilo_repo_get_with_mensajes(
    test_session: AsyncSession, hilo_repo: HiloMensajeRepository,
    msg_repo: MensajeRepository,
) -> None:
    """Test retrieving a thread with its messages eagerly loaded."""
    tenant, user1, user2 = await _seed_tenant_and_users(test_session)

    hilo = HiloMensaje(
        tenant_id=TENANT_ID,
        asunto="Hilo con mensajes",
        participantes=[user1.id, user2.id],
    )
    test_session.add(hilo)
    await test_session.flush()

    msg1 = Mensaje(
        tenant_id=TENANT_ID, hilo_id=hilo.id,
        remitente_id=user1.id, contenido="Mensaje 1",
    )
    msg2 = Mensaje(
        tenant_id=TENANT_ID, hilo_id=hilo.id,
        remitente_id=user2.id, contenido="Mensaje 2",
    )
    test_session.add_all([msg1, msg2])
    await test_session.flush()

    loaded = await hilo_repo.get_with_mensajes(hilo.id)
    assert loaded is not None
    assert loaded.asunto == "Hilo con mensajes"
    assert len(loaded.mensajes) == 2


@pytest.mark.asyncio
async def test_hilo_repo_count_no_leidos(
    test_session: AsyncSession, hilo_repo: HiloMensajeRepository,
    msg_repo: MensajeRepository,
) -> None:
    """Test counting unread messages for a user."""
    tenant, user1, user2 = await _seed_tenant_and_users(test_session)

    hilo = HiloMensaje(
        tenant_id=TENANT_ID,
        asunto="No leidos test",
        participantes=[user1.id, user2.id],
    )
    test_session.add(hilo)
    await test_session.flush()

    # user1 sends 2 messages, user2 sends 1
    for i in range(2):
        test_session.add(Mensaje(
            tenant_id=TENANT_ID, hilo_id=hilo.id,
            remitente_id=user1.id, contenido=f"De user1 #{i}",
        ))
    test_session.add(Mensaje(
        tenant_id=TENANT_ID, hilo_id=hilo.id,
        remitente_id=user2.id, contenido="De user2",
    ))
    await test_session.flush()

    # user1 has 1 unread (from user2)
    count_u1 = await hilo_repo.count_no_leidos(hilo.id, user1.id)
    assert count_u1 == 1

    # user2 has 2 unread (from user1)
    count_u2 = await hilo_repo.count_no_leidos(hilo.id, user2.id)
    assert count_u2 == 2


@pytest.mark.asyncio
async def test_msg_repo_create(test_session: AsyncSession, msg_repo: MensajeRepository) -> None:
    """Test creating a Mensaje via repository."""
    _, user1, _ = await _seed_tenant_and_users(test_session)

    hilo = HiloMensaje(tenant_id=TENANT_ID, asunto="Test", participantes=[user1.id])
    test_session.add(hilo)
    await test_session.flush()

    msg = Mensaje(
        tenant_id=TENANT_ID,
        hilo_id=hilo.id,
        remitente_id=user1.id,
        contenido="Test message",
    )
    created = await msg_repo.create(msg)

    assert created.id is not None
    assert created.contenido == "Test message"


@pytest.mark.asyncio
async def test_msg_repo_list_by_hilo(
    test_session: AsyncSession, msg_repo: MensajeRepository,
) -> None:
    """Test listing messages by thread."""
    _, user1, _ = await _seed_tenant_and_users(test_session)

    hilo = HiloMensaje(tenant_id=TENANT_ID, asunto="Test", participantes=[user1.id])
    test_session.add(hilo)
    await test_session.flush()

    msg1 = Mensaje(tenant_id=TENANT_ID, hilo_id=hilo.id, remitente_id=user1.id, contenido="Primero")
    msg2 = Mensaje(tenant_id=TENANT_ID, hilo_id=hilo.id, remitente_id=user1.id, contenido="Segundo")
    test_session.add_all([msg1, msg2])
    await test_session.flush()

    mensajes = await msg_repo.list_by_hilo(hilo.id)
    assert len(mensajes) == 2
    assert mensajes[0].contenido == "Primero"
    assert mensajes[1].contenido == "Segundo"


@pytest.mark.asyncio
async def test_msg_repo_marcar_leidos(
    test_session: AsyncSession, msg_repo: MensajeRepository,
) -> None:
    """Test marking messages as read."""
    tenant, user1, user2 = await _seed_tenant_and_users(test_session)

    hilo = HiloMensaje(
        tenant_id=TENANT_ID,
        asunto="Leidos test",
        participantes=[user1.id, user2.id],
    )
    test_session.add(hilo)
    await test_session.flush()

    # user1 sends 2, user2 sends 1
    msg1 = Mensaje(tenant_id=TENANT_ID, hilo_id=hilo.id, remitente_id=user1.id, contenido="A")
    msg2 = Mensaje(tenant_id=TENANT_ID, hilo_id=hilo.id, remitente_id=user1.id, contenido="B")
    msg3 = Mensaje(tenant_id=TENANT_ID, hilo_id=hilo.id, remitente_id=user2.id, contenido="C")
    test_session.add_all([msg1, msg2, msg3])
    await test_session.flush()

    # user1 marks as read — only msg3 (from user2) should be marked
    count = await msg_repo.marcar_leidos(hilo.id, user1.id)
    assert count == 1

    # Verify
    await test_session.refresh(msg3)
    assert msg3.leido_at is not None
