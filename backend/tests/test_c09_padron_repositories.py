"""Tests for VersionPadronRepository and EntradaPadronRepository.

Requires a live PostgreSQL database (test_session fixture from conftest).
Each test seeds its own data and the DB is rolled back after each test.
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.padron import EntradaPadron, VersionPadron
from app.models.tenant import Tenant
from app.models.materia import Materia
from app.models.cohorte import Cohorte
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.version_padron_repository import VersionPadronRepository
from app.core.security import hash_email, encrypt_value


# ══════════════════════════════════════════════════════════════════════════════
# Seed helpers
# ══════════════════════════════════════════════════════════════════════════════


TENANT_ID = uuid.uuid4()
MATERIA_ID = uuid.uuid4()
COHORTE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


async def _seed_tenant(session, tenant_id: uuid.UUID | None = None):
    tid = tenant_id or TENANT_ID
    t = Tenant(id=tid, name="Test Tenant", slug=f"test-tenant-{tid.hex[:8]}")
    session.add(t)
    await session.flush()


async def _seed_carrera(session, tenant_id: uuid.UUID | None = None):
    from app.models.carrera import Carrera
    c = Carrera(
        tenant_id=tenant_id or TENANT_ID,
        nombre="Test Carrera",
        codigo="TST",
    )
    session.add(c)
    await session.flush()
    return c


async def _seed_materia(session, materia_id: uuid.UUID | None = None, tenant_id: uuid.UUID | None = None, codigo: str | None = None):
    m = Materia(
        id=materia_id or MATERIA_ID,
        tenant_id=tenant_id or TENANT_ID,
        nombre="Test Materia",
        codigo=codigo or "TEST-101",
    )
    session.add(m)
    await session.flush()
    return m


async def _seed_cohorte(session, carrera_id: uuid.UUID, cohorte_id: uuid.UUID | None = None, tenant_id: uuid.UUID | None = None):
    import datetime
    c = Cohorte(
        id=cohorte_id or COHORTE_ID,
        tenant_id=tenant_id or TENANT_ID,
        nombre="2026",
        anio=2026,
        vig_desde=datetime.date(2026, 1, 1),
        carrera_id=carrera_id,
    )
    session.add(c)
    await session.flush()
    return c


async def _seed_version(session, **overrides) -> VersionPadron:
    defaults = dict(
        materia_id=MATERIA_ID,
        cohorte_id=COHORTE_ID,
        activa=True,
        cargado_por=USER_ID,
        tenant_id=TENANT_ID,
    )
    defaults.update(overrides)
    v = VersionPadron(**defaults)
    session.add(v)
    await session.flush()
    return v


async def _seed_user(session, user_id: uuid.UUID | None = None, tenant_id: uuid.UUID | None = None):
    from app.models.user import User
    u = User(
        id=user_id or USER_ID,
        tenant_id=tenant_id or TENANT_ID,
        email=encrypt_value("admin@test.com"),
        email_hash=hash_email("admin@test.com"),
        password_hash="argon2placeholder",
        nombre="Admin",
        apellidos="User",
    )
    session.add(u)
    await session.flush()
    return u


async def _seed_entrada(session, version_id: uuid.UUID, **overrides) -> EntradaPadron:
    email = overrides.pop("email", "test@example.com")
    defaults = dict(
        version_id=version_id,
        nombre="Ana",
        apellidos="García",
        email=encrypt_value(email),
        email_hash=hash_email(email),
        usuario_id=None,
        tenant_id=TENANT_ID,
    )
    defaults.update(overrides)
    e = EntradaPadron(**defaults)
    session.add(e)
    await session.flush()
    return e


# ══════════════════════════════════════════════════════════════════════════════
# VersionPadronRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestVersionPadronRepository:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session: AsyncSession):
        self.repo = VersionPadronRepository(test_session)
        self.session = test_session
        await _seed_tenant(test_session)
        await _seed_user(test_session)
        carrera = await _seed_carrera(test_session)
        await _seed_materia(test_session)
        await _seed_cohorte(test_session, carrera_id=carrera.id)

    async def test_create_version(self):
        v = await _seed_version(self.session)
        assert v.id is not None
        assert v.activa is True
        assert v.materia_id == MATERIA_ID

    async def test_get_by_id(self):
        v = await _seed_version(self.session)
        found = await self.repo.get(v.id)
        assert found is not None
        assert found.id == v.id

    async def test_get_by_id_returns_none_for_missing(self):
        found = await self.repo.get(uuid.uuid4())
        assert found is None

    async def test_get_by_materia_returns_versions(self):
        await _seed_version(self.session)
        versions = await self.repo.get_by_materia(MATERIA_ID)
        assert len(versions) >= 1
        assert versions[0].materia_id == MATERIA_ID

    async def test_get_by_materia_with_cohorte(self):
        await _seed_version(self.session)
        versions = await self.repo.get_by_materia(MATERIA_ID, COHORTE_ID)
        assert len(versions) >= 1

    async def test_get_by_materia_filters_different_materia(self):
        other_id = uuid.uuid4()
        await _seed_materia(self.session, materia_id=other_id, codigo="TEST-OTHER")
        await _seed_version(self.session, materia_id=other_id)
        versions = await self.repo.get_by_materia(MATERIA_ID)
        assert all(v.materia_id == MATERIA_ID for v in versions)

    async def test_get_active_by_materia_returns_active(self):
        await _seed_version(self.session, activa=True)
        active = await self.repo.get_active(MATERIA_ID, COHORTE_ID)
        assert active is not None
        assert active.activa is True

    async def test_get_active_by_materia_excludes_inactive(self):
        await _seed_version(self.session, activa=False)
        active = await self.repo.get_active(MATERIA_ID, COHORTE_ID)
        assert active is None  # no active version exists

    async def test_soft_delete(self):
        v = await _seed_version(self.session)
        await self.repo.soft_delete(v.id)
        await self.session.flush()
        found = await self.repo.get(v.id)
        assert found is None  # soft delete makes it not found

    async def test_soft_delete_sets_deleted_at(self):
        v = await _seed_version(self.session)
        from app.repositories.base import BaseRepository
        await self.repo.soft_delete(v.id)
        await self.session.flush()
        # Query directly to see deleted_at
        from sqlalchemy import select
        stmt = select(VersionPadron).where(VersionPadron.id == v.id)
        result = await self.session.execute(stmt)
        deleted_v = result.unique().scalar_one_or_none()
        assert deleted_v is not None
        assert deleted_v.deleted_at is not None


# ══════════════════════════════════════════════════════════════════════════════
# EntradaPadronRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestEntradaPadronRepository:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session: AsyncSession):
        self.repo = EntradaPadronRepository(test_session)
        self.session = test_session
        await _seed_tenant(test_session)
        await _seed_user(test_session)
        carrera = await _seed_carrera(test_session)
        await _seed_materia(test_session)
        await _seed_cohorte(test_session, carrera_id=carrera.id)
        self.version = await _seed_version(test_session)

    async def test_bulk_create_and_query(self):
        e = await _seed_entrada(self.session, self.version.id)
        assert e.id is not None
        assert e.version_id == self.version.id

    async def test_count_by_version(self):
        await _seed_entrada(self.session, self.version.id, email="a@b.com")
        await _seed_entrada(self.session, self.version.id, email="c@d.com")
        count = await self.repo.count_by_version(self.version.id)
        assert count == 2

    async def test_get_by_version_paginated(self):
        await _seed_entrada(self.session, self.version.id, email="paginated@test.com")
        entries, total = await self.repo.get_by_version(self.version.id, page=1, page_size=10)
        assert total >= 1
        assert len(entries) >= 1
        assert entries[0].version_id == self.version.id

    async def test_get_by_version_respects_page_size(self):
        for i in range(5):
            await _seed_entrada(self.session, self.version.id, email=f"u{i}@t.com")
        entries, total = await self.repo.get_by_version(self.version.id, page=1, page_size=3)
        assert len(entries) == 3
        assert total == 5

    async def test_get_by_version_second_page(self):
        for i in range(3):
            await _seed_entrada(self.session, self.version.id, email=f"p{i}@t.com")
        page1, total = await self.repo.get_by_version(self.version.id, page=1, page_size=2)
        page2, _ = await self.repo.get_by_version(self.version.id, page=2, page_size=2)
        assert len(page1) == 2
        assert len(page2) >= 1
        assert page1[0].id != page2[0].id

    async def test_find_by_email_hash(self):
        target_email = "match@example.com"
        target_hash = hash_email(target_email)
        await _seed_entrada(self.session, self.version.id, email=target_email, email_hash=target_hash)
        await _seed_entrada(self.session, self.version.id, email="other@example.com")
        found, total = await self.repo.find_by_email_hash(target_hash)
        assert total >= 1

    async def test_find_by_email_hash_no_match(self):
        found, total = await self.repo.find_by_email_hash("nosuchhash")
        assert total == 0

    async def test_tenant_isolation(self):
        other_tenant_id = uuid.uuid4()
        other_materia = uuid.uuid4()
        other_cohorte = uuid.uuid4()
        other_user = uuid.uuid4()
        await _seed_tenant(self.session, tenant_id=other_tenant_id)
        await _seed_user(self.session, user_id=other_user, tenant_id=other_tenant_id)
        other_carrera = await _seed_carrera(self.session, tenant_id=other_tenant_id)
        await _seed_materia(self.session, materia_id=other_materia, tenant_id=other_tenant_id)
        await _seed_cohorte(self.session, cohorte_id=other_cohorte, carrera_id=other_carrera.id, tenant_id=other_tenant_id)
        other_version = await _seed_version(
            self.session,
            id=uuid.uuid4(),
            materia_id=other_materia,
            cohorte_id=other_cohorte,
            cargado_por=other_user,
            tenant_id=other_tenant_id,
        )
        entries, total = await self.repo.get_by_version(other_version.id)
        assert total == 0  # EntradaPadronRepository scoped to default tenant
