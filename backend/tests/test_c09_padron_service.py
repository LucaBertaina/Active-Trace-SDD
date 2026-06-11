"""Tests for PadronService — RBAC scoping, vaciar materia (RN-04), audit logging.

Requires a live PostgreSQL database (test_session fixture from conftest).
Each test seeds its own data and the DB is rolled back after each test.

Covers:
  - 10.6: Service scoping (PROFESOR vs COORDINADOR)
  - 10.7: Audit log entries on padron operations
"""

from __future__ import annotations

import uuid
from datetime import date

import pytest
import pytest_asyncio
from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_value, hash_email
from app.models.asignacion import Asignacion
from app.models.cohorte import Cohorte
from app.models.materia import Materia
from app.models.padron import EntradaPadron, VersionPadron
from app.models.tenant import Tenant
from app.models.user import User
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.version_padron_repository import VersionPadronRepository
from app.services.audit_service import AUDIT_PADRON_CARGAR
from app.services.padron_service import PadronService

# ══════════════════════════════════════════════════════════════════════════════
# Shared test identifiers
# ══════════════════════════════════════════════════════════════════════════════

TENANT_ID = uuid.uuid4()
MATERIA_A_ID = uuid.uuid4()
MATERIA_B_ID = uuid.uuid4()
COHORTE_ID = uuid.uuid4()
PROFESOR_ID = uuid.uuid4()
COORDINADOR_ID = uuid.uuid4()
OTHER_USER_ID = uuid.uuid4()

# ══════════════════════════════════════════════════════════════════════════════
# Seed helpers
# ══════════════════════════════════════════════════════════════════════════════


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


async def _seed_materia(
    session,
    materia_id: uuid.UUID,
    codigo: str,
    tenant_id: uuid.UUID | None = None,
):
    m = Materia(
        id=materia_id,
        tenant_id=tenant_id or TENANT_ID,
        nombre=f"Materia {codigo}",
        codigo=codigo,
    )
    session.add(m)
    await session.flush()
    return m


async def _seed_cohorte(
    session,
    carrera_id: uuid.UUID,
    tenant_id: uuid.UUID | None = None,
):
    c = Cohorte(
        id=COHORTE_ID,
        tenant_id=tenant_id or TENANT_ID,
        nombre="2026",
        anio=2026,
        vig_desde=date(2026, 1, 1),
        carrera_id=carrera_id,
    )
    session.add(c)
    await session.flush()
    return c


async def _seed_user(
    session,
    user_id: uuid.UUID,
    email: str,
    tenant_id: uuid.UUID | None = None,
):
    u = User(
        id=user_id,
        tenant_id=tenant_id or TENANT_ID,
        email=encrypt_value(email),
        email_hash=hash_email(email),
        password_hash="argon2placeholder",
        nombre="Test",
        apellidos="User",
    )
    session.add(u)
    await session.flush()
    return u


async def _seed_asignacion(
    session,
    usuario_id: uuid.UUID,
    materia_id: uuid.UUID,
    tenant_id: uuid.UUID | None = None,
):
    from app.models.rol import Rol

    # Create a dummy Rol so the FK constraint is satisfied.
    # We don't need real permissions because tests cache them via request.state.permisos.
    rol = Rol(
        id=uuid.uuid4(),
        nombre="TEST",
        descripcion="Test role for seeds",
    )
    session.add(rol)
    await session.flush()

    a = Asignacion(
        usuario_id=usuario_id,
        rol_id=rol.id,
        materia_id=materia_id,
        tenant_id=tenant_id or TENANT_ID,
        desde=date(2026, 1, 1),
        comisiones=[],
    )
    session.add(a)
    await session.flush()
    return a


async def _seed_version(
    session,
    materia_id: uuid.UUID,
    cargado_por: uuid.UUID,
    cohorte_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
    **overrides,
) -> VersionPadron:
    kwargs = dict(
        materia_id=materia_id,
        cohorte_id=cohorte_id or COHORTE_ID,
        activa=True,
        cargado_por=cargado_por,
        tenant_id=tenant_id or TENANT_ID,
    )
    kwargs.update(overrides)
    v = VersionPadron(**kwargs)
    session.add(v)
    await session.flush()
    return v


async def _seed_entrada(
    session,
    version_id: uuid.UUID,
    email: str = "student@test.com",
    tenant_id: uuid.UUID | None = None,
) -> EntradaPadron:
    e = EntradaPadron(
        version_id=version_id,
        legajo="12345",
        nombre="Student",
        apellidos="Test",
        email=encrypt_value(email),
        email_hash=hash_email(email),
        tenant_id=tenant_id or TENANT_ID,
    )
    session.add(e)
    await session.flush()
    return e


# ══════════════════════════════════════════════════════════════════════════════
# Helper: create a mock FastAPI Request with the required state
# ══════════════════════════════════════════════════════════════════════════════


def _make_request(
    db_session: AsyncSession,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    permisos: set[str] | None = None,
) -> Request:
    """Create a minimal FastAPI Request with the necessary state attributes.

    Args:
        db_session: The DB session to attach to ``request.state.db_session``.
        user_id: The current user's UUID.
        tenant_id: The current tenant's UUID.
        permisos: Optional set of permission codes. If provided, the
            permission resolution will use this cached set instead of
            querying the DB — allowing us to control the effective scope
            directly.
    """
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/test",
        "headers": [],
        "query_string": b"",
        "client": ("127.0.0.1", 8000),
        "server": ("testserver", 80),
        "scheme": "http",
    }
    request = Request(scope)
    request.state.db_session = db_session
    request.state.current_user = {"id": user_id}
    request.state.tenant_id = tenant_id
    if permisos is not None:
        request.state.permisos = permisos
    return request


def _build_service(
    session: AsyncSession,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    permisos: set[str] | None = None,
) -> PadronService:
    """Build a PadronService with the given scope."""
    request = _make_request(session, user_id, tenant_id, permisos=permisos)
    return PadronService(
        VersionPadronRepository(session),
        EntradaPadronRepository(session),
        request,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 10.6 — Service scoping (RBAC)
# ══════════════════════════════════════════════════════════════════════════════


class TestPadronServiceScoping:
    """PadronService RBAC scoping — PROFESOR vs COORDINADOR access levels."""

    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session: AsyncSession):
        """Seed shared data for all tests in this class."""
        self.session = test_session
        await _seed_tenant(test_session)
        self.carrera = await _seed_carrera(test_session)
        await _seed_materia(test_session, MATERIA_A_ID, "MATE-A")
        await _seed_materia(test_session, MATERIA_B_ID, "MATE-B")
        await _seed_cohorte(test_session, self.carrera.id)
        self.profesor = await _seed_user(test_session, PROFESOR_ID, "profesor@test.com")
        self.coordinador = await _seed_user(
            test_session, COORDINADOR_ID, "coord@test.com"
        )
        self.other = await _seed_user(test_session, OTHER_USER_ID, "other@test.com")

    # ── list_versions scoping ──────────────────────────────────────────

    async def test_profesor_can_only_access_assigned_materia(self):
        """PROFESOR: list_versions succeeds for assigned materia, 403 for unassigned."""
        # Assign PROFESOR only to MATERIA_A
        await _seed_asignacion(self.session, PROFESOR_ID, MATERIA_A_ID)

        # Create versions in both materias
        await _seed_version(self.session, MATERIA_A_ID, PROFESOR_ID)
        await _seed_version(self.session, MATERIA_B_ID, OTHER_USER_ID)

        service = _build_service(
            self.session, PROFESOR_ID, TENANT_ID,
            permisos={"calificaciones:importar"},
        )

        # Assigned materia → OK
        versions_a = await service.list_versions(MATERIA_A_ID)
        assert len(versions_a) >= 1
        assert versions_a[0].materia_id == MATERIA_A_ID

        # Unassigned materia → 403
        with pytest.raises(HTTPException) as exc_info:
            await service.list_versions(MATERIA_B_ID)
        assert exc_info.value.status_code == 403

    async def test_coordinador_can_access_any_materia(self):
        """COORDINADOR with global scope: list_versions succeeds for any materia."""
        # Create versions in both materias
        await _seed_version(self.session, MATERIA_A_ID, PROFESOR_ID)
        await _seed_version(self.session, MATERIA_B_ID, OTHER_USER_ID)

        service = _build_service(
            self.session, COORDINADOR_ID, TENANT_ID,
            permisos={"admin:todo"},
        )

        # Both materias → OK
        versions_a = await service.list_versions(MATERIA_A_ID)
        assert len(versions_a) >= 1
        assert versions_a[0].materia_id == MATERIA_A_ID

        versions_b = await service.list_versions(MATERIA_B_ID)
        assert len(versions_b) >= 1
        assert versions_b[0].materia_id == MATERIA_B_ID

    # ── Vaciar materia scoping (RN-04) ─────────────────────────────────

    async def test_profesor_vacia_only_own_versions(self):
        """RN-04: PROFESOR only soft-deletes versions they created."""
        await _seed_asignacion(self.session, PROFESOR_ID, MATERIA_A_ID)

        # One version by PROFESOR, one by OTHER user
        v1 = await _seed_version(self.session, MATERIA_A_ID, PROFESOR_ID)
        v2 = await _seed_version(self.session, MATERIA_A_ID, OTHER_USER_ID)

        service = _build_service(
            self.session, PROFESOR_ID, TENANT_ID,
            permisos={"calificaciones:importar"},
        )

        result = await service.vaciar_materia(MATERIA_A_ID, confirm=True)

        # Only PROFESOR's version affected
        assert result.versiones_afectadas == 1

        # v1 should be soft-deleted
        from sqlalchemy import select

        stmt1 = select(VersionPadron).where(VersionPadron.id == v1.id)
        r1 = await self.session.execute(stmt1)
        v1_db = r1.unique().scalar_one_or_none()
        assert v1_db is not None
        assert v1_db.deleted_at is not None

        # v2 should remain
        stmt2 = select(VersionPadron).where(VersionPadron.id == v2.id)
        r2 = await self.session.execute(stmt2)
        v2_db = r2.unique().scalar_one_or_none()
        assert v2_db is not None
        assert v2_db.deleted_at is None

    async def test_coordinador_vacia_any_version(self):
        """COORDINADOR with global scope: vaciar deletes ALL versions."""
        # One version by PROFESOR, one by OTHER user
        v1 = await _seed_version(self.session, MATERIA_A_ID, PROFESOR_ID)
        v2 = await _seed_version(self.session, MATERIA_A_ID, OTHER_USER_ID)

        service = _build_service(
            self.session, COORDINADOR_ID, TENANT_ID,
            permisos={"admin:todo"},
        )

        result = await service.vaciar_materia(MATERIA_A_ID, confirm=True)

        # Both versions affected
        assert result.versiones_afectadas == 2

        from sqlalchemy import select

        stmt1 = select(VersionPadron).where(VersionPadron.id == v1.id)
        r1 = await self.session.execute(stmt1)
        v1_db = r1.unique().scalar_one_or_none()
        assert v1_db is not None
        assert v1_db.deleted_at is not None

        stmt2 = select(VersionPadron).where(VersionPadron.id == v2.id)
        r2 = await self.session.execute(stmt2)
        v2_db = r2.unique().scalar_one_or_none()
        assert v2_db is not None
        assert v2_db.deleted_at is not None

    # ── Vaciar requires confirm flag ──────────────────────────────────

    async def test_vaciar_requires_confirm(self):
        """vaciar_materia raises 400 if confirm=False."""
        await _seed_asignacion(self.session, PROFESOR_ID, MATERIA_A_ID)

        service = _build_service(
            self.session, PROFESOR_ID, TENANT_ID,
            permisos={"calificaciones:importar"},
        )

        with pytest.raises(HTTPException) as exc_info:
            await service.vaciar_materia(MATERIA_A_ID, confirm=False)
        assert exc_info.value.status_code == 400


# ══════════════════════════════════════════════════════════════════════════════
# 10.7 — Audit logging
# ══════════════════════════════════════════════════════════════════════════════


class TestPadronServiceAudit:
    """Audit log entries generated by padron operations."""

    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session: AsyncSession):
        """Seed shared data for audit tests."""
        self.session = test_session
        await _seed_tenant(test_session)
        self.carrera = await _seed_carrera(test_session)
        await _seed_materia(test_session, MATERIA_A_ID, "MATE-A")
        await _seed_cohorte(test_session, self.carrera.id)
        self.user = await _seed_user(test_session, PROFESOR_ID, "audit@test.com")
        await _seed_asignacion(self.session, PROFESOR_ID, MATERIA_A_ID)
        self.audit_repo = AuditLogRepository(test_session)

    async def test_vaciar_materia_generates_audit_entry(self):
        """vaciar_materia creates an AUDIT_PADRON_CARGAR entry with tipo='vaciar'."""
        # Arrange: create versions with entries
        v = await _seed_version(self.session, MATERIA_A_ID, PROFESOR_ID)
        await _seed_entrada(self.session, v.id, "student1@test.com")
        await _seed_entrada(self.session, v.id, "student2@test.com")

        service = _build_service(
            self.session, PROFESOR_ID, TENANT_ID,
            permisos={"calificaciones:importar"},
        )

        # Act
        result = await service.vaciar_materia(MATERIA_A_ID, confirm=True)

        # Assert: audit entry created
        entries = await self.audit_repo.get_many(
            tenant_id=TENANT_ID,
            accion=AUDIT_PADRON_CARGAR,
        )
        assert len(entries) >= 1

        entry = entries[0]
        assert entry.accion == AUDIT_PADRON_CARGAR
        assert entry.actor_id == PROFESOR_ID
        assert entry.tenant_id == TENANT_ID
        assert entry.detalle is not None
        assert entry.detalle.get("tipo") == "vaciar"
        assert entry.detalle.get("materia_id") == str(MATERIA_A_ID)
        assert entry.detalle.get("versiones_afectadas") == 1
        assert entry.detalle.get("entradas_afectadas") == 2

    async def test_vaciar_with_no_versions_does_not_write_audit(self):
        """vaciar_materia with no matching versions returns early without audit entry."""
        # No versions created at all

        service = _build_service(
            self.session, PROFESOR_ID, TENANT_ID,
            permisos={"calificaciones:importar"},
        )

        # Act
        result = await service.vaciar_materia(MATERIA_A_ID, confirm=True)

        # Assert: 0 versions affected
        assert result.versiones_afectadas == 0

        # No audit entry should exist when nothing was actually deleted
        entries = await self.audit_repo.get_many(
            tenant_id=TENANT_ID,
            accion=AUDIT_PADRON_CARGAR,
        )
        vaciar_entries = [e for e in entries if e.detalle and e.detalle.get("tipo") == "vaciar"]
        assert len(vaciar_entries) == 0
