"""Tests for C-20 services: PerfilService and InboxService.

Tests PII decryption/encryption, CUIL read-only, audit logging,
thread membership validation, and inbox operations.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.user import User
from app.models.enums import EstadoUsuario
from app.core.security import hash_email, encrypt_value, hash_password, decrypt_value
from app.repositories.user_repository import UserRepository
from app.schemas.perfil import PerfilUpdate
from app.schemas.inbox import HiloCreate, MensajeCreate
from app.services.perfil_service import PerfilService
from app.services.inbox_service import InboxService
from fastapi import HTTPException

TENANT_ID = uuid.uuid4()


async def _seed_tenant(session: AsyncSession) -> Tenant:
    """Seed a single tenant (idempotent for the current transaction)."""
    tenant = Tenant(id=TENANT_ID, name="Test Tenant", slug=f"test-{TENANT_ID.hex[:8]}")
    session.add(tenant)
    await session.flush()
    return tenant


async def _seed_tenant_user(
    session: AsyncSession, user_id: uuid.UUID | None = None,
    email: str = "test@example.com",
    nombre: str = "Test",
    apellidos: str = "User",
    create_tenant: bool = True,
) -> tuple[Tenant, User]:
    """Seed a tenant (once) and a user."""
    if create_tenant:
        tenant = await _seed_tenant(session)
    else:
        tenant = await session.get(Tenant, TENANT_ID)
        assert tenant is not None

    user = User(
        id=user_id or uuid.uuid4(),
        tenant_id=TENANT_ID,
        email=encrypt_value(email),
        email_hash=hash_email(email),
        password_hash=hash_password("testpass"),
        nombre=nombre,
        apellidos=apellidos,
        estado=EstadoUsuario.ACTIVO,
        cbu=encrypt_value("0000003100000000000001"),
        cuil=encrypt_value("20-12345678-9"),
        dni=encrypt_value("12345678"),
    )
    session.add(user)
    await session.flush()
    return tenant, user


@pytest.mark.asyncio
async def test_perfil_service_obtener_perfil_decrypts_pii(
    test_session: AsyncSession,
) -> None:
    """Test obtener_perfil decrypts PII fields."""
    tenant, user = await _seed_tenant_user(test_session)
    service = PerfilService(test_session, tenant_id=TENANT_ID)

    profile = await service.obtener_perfil(user.id)

    assert profile is not None
    assert profile.dni == "12345678"  # decrypted
    assert profile.cuil == "20-12345678-9"  # decrypted
    assert profile.cbu == "0000003100000000000001"  # decrypted


@pytest.mark.asyncio
async def test_perfil_service_actualizar_excluye_cuil(
    test_session: AsyncSession,
) -> None:
    """Test actualizar_perfil does not modify CUIL (CUIL is not in PerfilUpdate schema)."""
    tenant, user = await _seed_tenant_user(test_session)
    original_cuil_encrypted = user.cuil
    original_cuil = decrypt_value(original_cuil_encrypted)

    service = PerfilService(test_session, tenant_id=TENANT_ID)
    # PerfilUpdate has no 'cuil' field — only non-CUIL fields
    data = PerfilUpdate(nombre="NuevoNombre")

    updated = await service.actualizar_perfil(user.id, data)
    assert updated is not None
    assert updated.nombre == "NuevoNombre"
    # CUIL should remain unchanged
    decrypted_cuil = decrypt_value(
        (await UserRepository(test_session, tenant_id=TENANT_ID).get(user.id)).cuil
    )
    assert decrypted_cuil == original_cuil


@pytest.mark.asyncio
async def test_perfil_service_actualizar_cifra_pii(
    test_session: AsyncSession,
) -> None:
    """Test actualizar_perfil re-encrypts PII fields on save."""
    tenant, user = await _seed_tenant_user(test_session)
    service = PerfilService(test_session, tenant_id=TENANT_ID)

    new_cbu = "0000003100000000000999"
    data = PerfilUpdate(cbu=new_cbu)
    await service.actualizar_perfil(user.id, data)

    # Refresh from DB to get raw encrypted values (service returns decrypted in memory)
    await test_session.refresh(user)
    raw_user = user
    assert raw_user.cbu != new_cbu  # should be encrypted
    assert decrypt_value(raw_user.cbu) == new_cbu  # but decrypts correctly


@pytest.mark.asyncio
async def test_inbox_service_listar_hilos(
    test_session: AsyncSession,
) -> None:
    """Test listing threads for a user."""
    tenant, user1 = await _seed_tenant_user(test_session, email="user1@test.com")
    _, user2 = await _seed_tenant_user(
        test_session, email="user2@test.com", nombre="User2",
        create_tenant=False,
    )

    service = InboxService(test_session, tenant_id=TENANT_ID)
    data = HiloCreate(
        asunto="Test thread",
        participantes=[user2.id],
        contenido="Hola User2",
    )
    await service.crear_hilo(user1.id, data)

    # user1 should see 1 thread
    hilos_u1 = await service.listar_hilos(user1.id)
    assert len(hilos_u1) == 1
    assert hilos_u1[0].asunto == "Test thread"
    assert hilos_u1[0].cantidad_mensajes == 1


@pytest.mark.asyncio
async def test_inbox_service_crear_hilo_incluye_remitente(
    test_session: AsyncSession,
) -> None:
    """Test crear_hilo adds the sender to participants automatically."""
    tenant, user1 = await _seed_tenant_user(test_session, email="u1@test.com")
    _, user2 = await _seed_tenant_user(
        test_session, email="u2@test.com", nombre="User2",
        create_tenant=False,
    )

    service = InboxService(test_session, tenant_id=TENANT_ID)
    data = HiloCreate(
        asunto="Auto include",
        participantes=[user2.id],
        contenido="Hello",
    )
    result = await service.crear_hilo(user1.id, data)

    assert user1.id in result.participantes
    assert user2.id in result.participantes


@pytest.mark.asyncio
async def test_inbox_service_responder_hilo(
    test_session: AsyncSession,
) -> None:
    """Test responding to an existing thread."""
    tenant, user1 = await _seed_tenant_user(test_session, email="a@test.com")
    _, user2 = await _seed_tenant_user(
        test_session, email="b@test.com", nombre="User2",
        create_tenant=False,
    )

    service = InboxService(test_session, tenant_id=TENANT_ID)
    data = HiloCreate(asunto="Resp test", participantes=[user2.id], contenido="First")
    hilo_result = await service.crear_hilo(user1.id, data)

    # Respond as user2
    response = await service.responder_hilo(
        hilo_result.id, user2.id, MensajeCreate(contenido="Response!"),
    )
    assert response.contenido == "Response!"
    assert response.hilo_id == hilo_result.id

    # Should have 2 messages now
    hilos = await service.listar_hilos(user1.id)
    assert hilos[0].cantidad_mensajes == 2


@pytest.mark.asyncio
async def test_inbox_service_validacion_pertenencia(
    test_session: AsyncSession,
) -> None:
    """Test that non-participants get 403 when reading/responding."""
    tenant, user1 = await _seed_tenant_user(test_session, email="u1@test.com")
    _, user2 = await _seed_tenant_user(test_session, email="u2@test.com", create_tenant=False)
    _, user3 = await _seed_tenant_user(
        test_session, email="u3@test.com", nombre="User3", create_tenant=False,
    )

    service = InboxService(test_session, tenant_id=TENANT_ID)
    data = HiloCreate(
        asunto="Private",
        participantes=[user2.id],
        contenido="Only user2 can see",
    )
    hilo = await service.crear_hilo(user1.id, data)

    # user3 should get 403 when reading
    with pytest.raises(HTTPException) as exc:
        await service.obtener_hilo(hilo.id, user3.id)
    assert exc.value.status_code == 403

    # user3 should get 403 when responding
    with pytest.raises(HTTPException) as exc:
        await service.responder_hilo(
            hilo.id, user3.id, MensajeCreate(contenido="Hack"),
        )
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_inbox_service_participante_invalido(
    test_session: AsyncSession,
) -> None:
    """Test that creating a thread with non-existent participant returns 422."""
    tenant, user1 = await _seed_tenant_user(test_session, email="u1@test.com")

    service = InboxService(test_session, tenant_id=TENANT_ID)
    fake_id = uuid.uuid4()
    data = HiloCreate(
        asunto="Fake",
        participantes=[fake_id],
        contenido="To fake user",
    )

    with pytest.raises(HTTPException) as exc:
        await service.crear_hilo(user1.id, data)
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_inbox_service_audit_log(
    test_session: AsyncSession,
) -> None:
    """Test that audit logs are created for messaging actions."""
    tenant, user1 = await _seed_tenant_user(test_session, email="u1@test.com")
    _, user2 = await _seed_tenant_user(test_session, email="u2@test.com", create_tenant=False)

    from app.models.audit_log import AuditLog
    from sqlalchemy import select

    service = InboxService(test_session, tenant_id=TENANT_ID)
    data = HiloCreate(
        asunto="Audit test",
        participantes=[user2.id],
        contenido="Check audit",
    )
    await service.crear_hilo(user1.id, data)

    # Check audit log exists
    result = await test_session.execute(
        select(AuditLog).where(AuditLog.actor_id == user1.id)
    )
    logs = result.scalars().all()
    assert len(logs) >= 1
    assert logs[-1].accion == "MENSAJE_ENVIAR"
