"""Tests for C-20 models: HiloMensaje and Mensaje.

Tests model creation, fields, relationships, and JSONB participant storage.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hilo_mensaje import HiloMensaje
from app.models.mensaje import Mensaje
from app.models.user import User
from app.models.tenant import Tenant
from app.models.enums import EstadoUsuario
from app.core.security import hash_email, encrypt_value, hash_password


@pytest.mark.asyncio
async def test_hilo_mensaje_creation(test_session: AsyncSession) -> None:
    """Test HiloMensaje can be created with required fields."""
    tenant = Tenant(name="Test", slug="test")
    test_session.add(tenant)
    await test_session.flush()

    hilo = HiloMensaje(
        tenant_id=tenant.id,
        asunto="Consulta sobre horarios",
        participantes=[uuid.uuid4(), uuid.uuid4()],
    )
    test_session.add(hilo)
    await test_session.flush()

    assert hilo.id is not None
    assert hilo.asunto == "Consulta sobre horarios"
    assert len(hilo.participantes) == 2
    assert isinstance(hilo.participantes[0], uuid.UUID)
    assert hilo.created_at is not None
    assert hilo.updated_at is not None
    assert hilo.deleted_at is None


@pytest.mark.asyncio
async def test_mensaje_creation(test_session: AsyncSession) -> None:
    """Test Mensaje can be created with required fields."""
    tenant = Tenant(name="Test", slug="test")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=encrypt_value("user@test.com"),
        email_hash=hash_email("user@test.com"),
        password_hash=hash_password("testpass"),
        nombre="Test",
        apellidos="User",
        estado=EstadoUsuario.ACTIVO,
    )
    test_session.add(user)
    await test_session.flush()

    hilo = HiloMensaje(
        tenant_id=tenant.id,
        asunto="Test",
        participantes=[user.id],
    )
    test_session.add(hilo)
    await test_session.flush()

    mensaje = Mensaje(
        tenant_id=tenant.id,
        hilo_id=hilo.id,
        remitente_id=user.id,
        contenido="Hola, esto es un mensaje de prueba",
    )
    test_session.add(mensaje)
    await test_session.flush()

    assert mensaje.id is not None
    assert mensaje.hilo_id == hilo.id
    assert mensaje.remitente_id == user.id
    assert mensaje.contenido == "Hola, esto es un mensaje de prueba"
    assert mensaje.leido_at is None
    assert mensaje.created_at is not None


@pytest.mark.asyncio
async def test_mensaje_relationship_hilo(test_session: AsyncSession) -> None:
    """Test Mensaje loads hilo relationship correctly."""
    tenant = Tenant(name="Test", slug="test")
    test_session.add(tenant)
    await test_session.flush()

    user = User(
        tenant_id=tenant.id,
        email=encrypt_value("user2@test.com"),
        email_hash=hash_email("user2@test.com"),
        password_hash=hash_password("testpass"),
        nombre="Test2",
        apellidos="User2",
        estado=EstadoUsuario.ACTIVO,
    )
    test_session.add(user)
    await test_session.flush()

    hilo = HiloMensaje(
        tenant_id=tenant.id,
        asunto="Con asunto",
        participantes=[user.id],
    )
    test_session.add(hilo)
    await test_session.flush()

    msg = Mensaje(
        tenant_id=tenant.id,
        hilo_id=hilo.id,
        remitente_id=user.id,
        contenido="Test relación",
    )
    test_session.add(msg)
    await test_session.flush()

    # Refresh to ensure relationships load
    await test_session.refresh(msg)

    assert msg.hilo is not None
    assert msg.hilo.id == hilo.id
    assert msg.hilo.asunto == "Con asunto"


@pytest.mark.asyncio
async def test_hilo_mensaje_participantes_jsonb(test_session: AsyncSession) -> None:
    """Test HiloMensaje.participantes stores UUIDs as JSONB array."""
    tenant = Tenant(name="Test", slug="test")
    test_session.add(tenant)
    await test_session.flush()

    pid1 = uuid.uuid4()
    pid2 = uuid.uuid4()

    hilo = HiloMensaje(
        tenant_id=tenant.id,
        asunto="Participantes test",
        participantes=[pid1, pid2],
    )
    test_session.add(hilo)
    await test_session.flush()

    # Read back from DB
    result = await test_session.execute(
        select(HiloMensaje).where(HiloMensaje.id == hilo.id)
    )
    loaded = result.scalar_one()

    assert pid1 in loaded.participantes
    assert pid2 in loaded.participantes
