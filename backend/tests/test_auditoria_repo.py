"""Tests for new aggregation methods in AuditLogRepository and ComunicacionRepository.

Groups 1-2: Repository aggregation methods.
Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog  # noqa: F401
from app.models.comunicacion import Comunicacion  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.materia import Materia  # noqa: F401
from app.models.enums import EstadoComunicacion


# ══════════════════════════════════════════════════════════════════════════════
# Fixtures compartidos
# ══════════════════════════════════════════════════════════════════════════════


@pytest_asyncio.fixture
async def repo_ctx(test_session: AsyncSession) -> dict:
    """Create tenant, actor, materia, and return IDs for tests."""
    from app.repositories.audit_log_repository import AuditLogRepository

    tenant = Tenant(name="Auditoria Test", slug="auditoria-test")
    test_session.add(tenant)
    await test_session.flush()

    actor = User(
        tenant_id=tenant.id,
        email="auditoria_actor@test.com",
        email_hash="auditoria_actor_hash",
        password_hash="hash",
        nombre="Actor",
        apellidos="Test",
    )
    test_session.add(actor)
    await test_session.flush()

    materia = Materia(
        tenant_id=tenant.id,
        codigo="AUD101",
        nombre="Auditoría Test",
    )
    test_session.add(materia)
    await test_session.flush()

    repo = AuditLogRepository(test_session)
    return {
        "tenant_id": tenant.id,
        "actor_id": actor.id,
        "materia_id": materia.id,
        "repo": repo,
        "db": test_session,
    }


@pytest_asyncio.fixture
async def repo_ctx_with_entries(repo_ctx: dict) -> dict:
    """Create repo context with multiple audit log entries."""
    repo = repo_ctx["repo"]
    db = repo_ctx["db"]
    tenant_id = repo_ctx["tenant_id"]
    actor_id = repo_ctx["actor_id"]
    materia_id = repo_ctx["materia_id"]

    now = datetime.now(timezone.utc)

    # Entry 1: today, materia, accion IMPORTAR
    await repo.create(AuditLog(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        actor_id=actor_id,
        materia_id=materia_id,
        accion="CALIFICACIONES_IMPORTAR",
        filas_afectadas=10,
        ip="SYSTEM",
        fecha_hora=now,
    ))

    # Entry 2: today, materia, accion ENVIAR
    await repo.create(AuditLog(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        actor_id=actor_id,
        materia_id=materia_id,
        accion="COMUNICACION_ENVIAR",
        filas_afectadas=5,
        ip="SYSTEM",
        fecha_hora=now,
    ))

    # Entry 3: yesterday, materia, accion IMPORTAR
    yesterday = (now.replace(hour=0, minute=0, second=0, microsecond=0)
                 - timedelta(days=1))
    await repo.create(AuditLog(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        actor_id=actor_id,
        materia_id=materia_id,
        accion="CALIFICACIONES_IMPORTAR",
        filas_afectadas=3,
        ip="SYSTEM",
        fecha_hora=yesterday,
    ))

    # Entry 4: different tenant (for isolation tests)
    tenant_b = Tenant(name="Auditoria B", slug="auditoria-b")
    db.add(tenant_b)
    await db.flush()

    await repo.create(AuditLog(
        id=uuid.uuid4(),
        tenant_id=tenant_b.id,
        actor_id=actor_id,
        materia_id=materia_id,
        accion="CALIFICACIONES_IMPORTAR",
        filas_afectadas=99,
        ip="SYSTEM",
        fecha_hora=now,
    ))

    await db.flush()
    return repo_ctx


@pytest_asyncio.fixture
async def comunicacion_ctx(repo_ctx: dict) -> dict:
    """Create repo context with multiple communication entries."""
    from app.repositories.comunicacion_repository import ComunicacionRepository

    db = repo_ctx["db"]
    tenant_id = repo_ctx["tenant_id"]
    actor_id = repo_ctx["actor_id"]
    materia_id = repo_ctx["materia_id"]

    now = datetime.now(timezone.utc)

    com_repo = ComunicacionRepository(db)

    # Entry 1: Enviado
    c1 = Comunicacion(
        tenant_id=tenant_id,
        enviado_por=actor_id,
        lote_id=uuid.uuid4(),
        materia_id=materia_id,
        destinatario="test1@test.com",
        asunto="Test 1",
        cuerpo="Cuerpo 1",
        estado=EstadoComunicacion.ENVIADO,
    )
    c1.created_at = now
    await com_repo.create(c1)

    # Entry 2: Pendiente
    c2 = Comunicacion(
        tenant_id=tenant_id,
        enviado_por=actor_id,
        lote_id=uuid.uuid4(),
        materia_id=materia_id,
        destinatario="test2@test.com",
        asunto="Test 2",
        cuerpo="Cuerpo 2",
        estado=EstadoComunicacion.PENDIENTE,
    )
    c2.created_at = now
    await com_repo.create(c2)

    # Entry 3: Error
    c3 = Comunicacion(
        tenant_id=tenant_id,
        enviado_por=actor_id,
        lote_id=uuid.uuid4(),
        materia_id=materia_id,
        destinatario="test3@test.com",
        asunto="Test 3",
        cuerpo="Cuerpo 3",
        estado=EstadoComunicacion.ERROR,
    )
    c3.created_at = now
    await com_repo.create(c3)

    # Entry 4: different tenant
    tenant_b = Tenant(name="Com B", slug="com-b")
    db.add(tenant_b)
    await db.flush()

    c4 = Comunicacion(
        tenant_id=tenant_b.id,
        enviado_por=actor_id,
        lote_id=uuid.uuid4(),
        materia_id=materia_id,
        destinatario="test4@test.com",
        asunto="Test 4",
        cuerpo="Cuerpo 4",
        estado=EstadoComunicacion.ENVIADO,
    )
    c4.created_at = now
    await com_repo.create(c4)

    await db.flush()
    return {
        **repo_ctx,
        "com_repo": com_repo,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Group 1 — AuditLogRepository methods
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditLogRepositoryGetActionsPerDay:
    """Task 1.1 — get_actions_per_day()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_actions_grouped_by_day(self, repo_ctx_with_entries: dict):
        """WHEN calling get_actions_per_day without filters
        THEN it returns actions per day for the tenant."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        result = await repo.get_actions_per_day(tenant_id=tenant_id)

        assert len(result) >= 2  # At least 2 days with entries
        for row in result:
            assert "fecha" in row
            assert "total" in row
            assert isinstance(row["total"], int)
            assert row["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_date_range(self, repo_ctx_with_entries: dict):
        """WHEN calling get_actions_per_day with desde/hasta
        THEN only actions within the range are counted."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        now = datetime.now(timezone.utc)
        # Use a broad 24-hour window to cover the entries
        desde = (now - timedelta(hours=1)).isoformat()
        hasta = (now + timedelta(hours=1)).isoformat()

        result = await repo.get_actions_per_day(
            tenant_id=tenant_id, desde=desde, hasta=hasta,
        )

        assert len(result) >= 1
        for row in result:
            assert row["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_materia(self, repo_ctx_with_entries: dict):
        """WHEN calling get_actions_per_day with materia_ids
        THEN only actions for those materias are counted."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]
        materia_id = repo_ctx_with_entries["materia_id"]

        other_materia = uuid.uuid4()
        result_empty = await repo.get_actions_per_day(
            tenant_id=tenant_id, materia_ids=[other_materia],
        )
        assert result_empty == [] or all(r["total"] == 0 for r in result_empty)

        result = await repo.get_actions_per_day(
            tenant_id=tenant_id, materia_ids=[materia_id],
        )
        assert len(result) >= 1
        assert result[0]["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_actor(self, repo_ctx_with_entries: dict):
        """WHEN calling get_actions_per_day with actor_id
        THEN only actions by that actor are counted."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]
        actor_id = repo_ctx_with_entries["actor_id"]

        result = await repo.get_actions_per_day(
            tenant_id=tenant_id, actor_id=actor_id,
        )
        assert len(result) >= 1
        assert result[0]["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_empty_tenant_returns_empty(self, repo_ctx: dict):
        """WHEN calling get_actions_per_day on a tenant with no entries
        THEN it returns an empty list."""
        repo = repo_ctx["repo"]
        tenant_id = repo_ctx["tenant_id"]

        result = await repo.get_actions_per_day(tenant_id=tenant_id)
        assert result == []


class TestAuditLogRepositoryGetInteractions:
    """Task 1.2 — get_interactions_by_docente_materia()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_interactions_grouped(self, repo_ctx_with_entries: dict):
        """WHEN calling get_interactions_by_docente_materia without filters
        THEN it returns interactions grouped by actor_id, materia_id, accion."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        result = await repo.get_interactions_by_docente_materia(
            tenant_id=tenant_id,
        )

        assert len(result) >= 2  # At least 2 different accion groups
        for row in result:
            assert "actor_id" in row
            assert "materia_id" in row
            assert "accion" in row
            assert "total" in row
            assert isinstance(row["total"], int)
            assert row["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_date_range(self, repo_ctx_with_entries: dict):
        """WHEN calling with desde/hasta
        THEN only interactions within range are returned."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        now = datetime.now(timezone.utc)
        desde = (now - timedelta(hours=1)).isoformat()
        hasta = (now + timedelta(hours=1)).isoformat()
        result = await repo.get_interactions_by_docente_materia(
            tenant_id=tenant_id,
            desde=desde,
            hasta=hasta,
        )
        assert len(result) >= 1
        assert result[0]["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_empty_tenant_returns_empty(self, repo_ctx: dict):
        """WHEN calling on a tenant with no entries
        THEN it returns an empty list."""
        repo = repo_ctx["repo"]
        tenant_id = repo_ctx["tenant_id"]

        result = await repo.get_interactions_by_docente_materia(
            tenant_id=tenant_id,
        )
        assert result == []


class TestAuditLogRepositoryGetRecentActions:
    """Tasks 1.3 + 1.4 — get_recent_actions() with _build_list_query extension."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_recent_actions_default_limit(self, repo_ctx_with_entries: dict):
        """WHEN calling get_recent_actions without limit
        THEN it returns up to 200 entries (or all if fewer)."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        result = await repo.get_recent_actions(tenant_id=tenant_id)

        assert len(result) >= 1
        for entry in result:
            assert isinstance(entry, AuditLog)
            assert entry.tenant_id == tenant_id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_configurable_limit(self, repo_ctx_with_entries: dict):
        """WHEN calling get_recent_actions with limit=2
        THEN it returns at most 2 entries."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        result = await repo.get_recent_actions(tenant_id=tenant_id, limit=2)

        assert len(result) <= 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_materia(self, repo_ctx_with_entries: dict):
        """WHEN calling get_recent_actions with materia_ids
        THEN only entries for those materias are returned."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]
        materia_id = repo_ctx_with_entries["materia_id"]

        result = await repo.get_recent_actions(
            tenant_id=tenant_id, materia_ids=[materia_id],
        )
        assert len(result) >= 1
        for entry in result:
            assert entry.materia_id == materia_id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_actor(self, repo_ctx_with_entries: dict):
        """WHEN calling get_recent_actions with actor_id
        THEN only entries by that actor are returned."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]
        actor_id = repo_ctx_with_entries["actor_id"]

        result = await repo.get_recent_actions(
            tenant_id=tenant_id, actor_id=actor_id,
        )
        assert len(result) >= 1
        for entry in result:
            assert entry.actor_id == actor_id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_ordering_by_fecha_hora_desc(self, repo_ctx_with_entries: dict):
        """WHEN calling get_recent_actions
        THEN entries are ordered by fecha_hora DESC (most recent first)."""
        repo = repo_ctx_with_entries["repo"]
        tenant_id = repo_ctx_with_entries["tenant_id"]

        result = await repo.get_recent_actions(tenant_id=tenant_id)

        if len(result) >= 2:
            assert result[0].fecha_hora >= result[1].fecha_hora


# ══════════════════════════════════════════════════════════════════════════════
# Group 2 — ComunicacionRepository methods
# ══════════════════════════════════════════════════════════════════════════════


class TestComunicacionRepositoryGetStatusDistribution:
    """Task 2.1 — get_status_distribution()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_status_distribution(self, comunicacion_ctx: dict):
        """WHEN calling get_status_distribution without filters
        THEN it returns distribution grouped by estado, enviado_por, materia_id."""
        com_repo = comunicacion_ctx["com_repo"]
        tenant_id = comunicacion_ctx["tenant_id"]

        result = await com_repo.get_status_distribution(tenant_id=tenant_id)

        assert len(result) >= 3  # At least 3 different estados
        for row in result:
            assert "enviado_por" in row
            assert "materia_id" in row
            assert "estado" in row
            assert "total" in row
            assert isinstance(row["total"], int)
            assert row["total"] > 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_materia(self, comunicacion_ctx: dict):
        """WHEN calling get_status_distribution with materia_ids
        THEN only communications for those materias are counted."""
        com_repo = comunicacion_ctx["com_repo"]
        tenant_id = comunicacion_ctx["tenant_id"]
        materia_id = comunicacion_ctx["materia_id"]

        result = await com_repo.get_status_distribution(
            tenant_id=tenant_id, materia_ids=[materia_id],
        )
        assert len(result) >= 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filter_by_sender(self, comunicacion_ctx: dict):
        """WHEN calling get_status_distribution with enviado_por
        THEN only communications by that sender are counted."""
        com_repo = comunicacion_ctx["com_repo"]
        tenant_id = comunicacion_ctx["tenant_id"]
        actor_id = comunicacion_ctx["actor_id"]

        result = await com_repo.get_status_distribution(
            tenant_id=tenant_id, enviado_por=actor_id,
        )
        assert len(result) >= 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_empty_tenant_returns_empty(self, repo_ctx: dict):
        """WHEN calling on a tenant with no communications
        THEN it returns an empty list."""
        from app.repositories.comunicacion_repository import ComunicacionRepository

        com_repo = ComunicacionRepository(repo_ctx["db"])
        tenant_id = repo_ctx["tenant_id"]

        result = await com_repo.get_status_distribution(tenant_id=tenant_id)
        assert result == []
