"""Tests for the Aviso (notice board) module — C-15.

Covers: enums, schemas, ORM models, repository, service, and API endpoints.
Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.aviso import AcknowledgmentAviso, Aviso
from app.models.enums import AlcanceAviso, SeveridadAviso
from app.schemas.aviso import (
    AvisoCreateSchema,
    AvisoListSchema,
    AvisoResponseSchema,
    AvisoUpdateSchema,
    ConfirmacionResponseSchema,
)

pytestmark = [pytest.mark.requires_db]


# ── Helpers ──────────────────────────────────────────────────────────────────


async def _crear_usuario(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    **kwargs: str,
) -> "User":
    """Create a minimal User record in the DB for FK integrity.

    Args:
        session: The async DB session.
        tenant_id: FK → tenant.id.
        kwargs: Override fields (email, nombre, apellidos, etc.).

    Returns:
        The persisted ``User`` instance.
    """
    from app.models.user import User

    user = User(
        tenant_id=tenant_id,
        email=kwargs.get("email", f"user_{uuid.uuid4().hex[:8]}@test.com"),
        email_hash=kwargs.get("email_hash", uuid.uuid4().hex),
        password_hash="hash",
        nombre=kwargs.get("nombre", "Test"),
        apellidos=kwargs.get("apellidos", "User"),
    )
    session.add(user)
    await session.flush()
    return user


async def _crear_materia(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    **kwargs: str,
) -> "Materia":
    """Create a minimal Materia record in the DB for FK integrity."""
    from app.models.materia import Materia

    materia = Materia(
        tenant_id=tenant_id,
        codigo=kwargs.get("codigo", f"MAT_{uuid.uuid4().hex[:6]}"),
        nombre=kwargs.get("nombre", "Materia de prueba"),
    )
    session.add(materia)
    await session.flush()
    return materia


async def _crear_carrera(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    **kwargs: str,
) -> "Carrera":
    """Create a minimal Carrera record in the DB for FK integrity."""
    from app.models.carrera import Carrera

    carrera = Carrera(
        tenant_id=tenant_id,
        codigo=kwargs.get("codigo", f"CARR_{uuid.uuid4().hex[:6]}"),
        nombre=kwargs.get("nombre", "Carrera de prueba"),
    )
    session.add(carrera)
    await session.flush()
    return carrera


async def _crear_cohorte(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    carrera_id: uuid.UUID,
    **kwargs: str | int,
) -> "Cohorte":
    """Create a minimal Cohorte record in the DB for FK integrity."""
    from app.models.cohorte import Cohorte
    from datetime import date

    cohorte = Cohorte(
        tenant_id=tenant_id,
        carrera_id=carrera_id,
        nombre=kwargs.get("nombre", f"COH_{uuid.uuid4().hex[:6]}"),
        anio=kwargs.get("anio", date.today().year),
        vig_desde=kwargs.get("vig_desde", date.today()),
    )
    session.add(cohorte)
    await session.flush()
    return cohorte


# ══════════════════════════════════════════════════════════════════════════════
# 9.1 — Enum tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEnums:
    """Suite: AlcanceAviso and SeveridadAviso enum values."""
    pytestmark = [pytest.mark.requires_db]

    def test_alcance_aviso_global_value(self):
        """GIVEN AlcanceAviso.GLOBAL
        WHEN its value is accessed
        THEN it SHALL be "Global"."""
        assert AlcanceAviso.GLOBAL.value == "Global"

    def test_alcance_aviso_por_materia_value(self):
        """GIVEN AlcanceAviso.POR_MATERIA
        WHEN its value is accessed
        THEN it SHALL be "PorMateria"."""
        assert AlcanceAviso.POR_MATERIA.value == "PorMateria"

    def test_alcance_aviso_por_cohorte_value(self):
        assert AlcanceAviso.POR_COHORTE.value == "PorCohorte"

    def test_alcance_aviso_por_rol_value(self):
        assert AlcanceAviso.POR_ROL.value == "PorRol"

    def test_severidad_aviso_info_value(self):
        assert SeveridadAviso.INFO.value == "Info"

    def test_severidad_aviso_advertencia_value(self):
        assert SeveridadAviso.ADVERTENCIA.value == "Advertencia"

    def test_severidad_aviso_critico_value(self):
        assert SeveridadAviso.CRITICO.value == "Critico"


# ══════════════════════════════════════════════════════════════════════════════
# 9.2 — Schema validation tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAvisoSchemas:
    """Suite: Pydantic schema validation."""
    pytestmark = [pytest.mark.requires_db]

    def test_create_schema_valid(self):
        """GIVEN valid data for AvisoCreateSchema
        WHEN the schema is instantiated
        THEN it SHALL be valid with expected defaults."""
        data = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Aviso importante",
            "cuerpo": "Este es un aviso importante",
            "inicio_en": datetime.now(timezone.utc),
        }
        schema = AvisoCreateSchema(**data)
        assert schema.alcance == AlcanceAviso.GLOBAL
        assert schema.severidad == SeveridadAviso.INFO
        assert schema.orden == 0
        assert schema.activo is True
        assert schema.requiere_ack is False

    def test_create_schema_rejects_extra_fields(self):
        """GIVEN data with an undeclared field
        WHEN AvisoCreateSchema is instantiated
        THEN a ValidationError SHALL be raised."""
        from pydantic import ValidationError

        data = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Test",
            "cuerpo": "Body",
            "inicio_en": datetime.now(timezone.utc),
            "campo_extra": "no deberia estar",
        }
        with pytest.raises(ValidationError):
            AvisoCreateSchema(**data)

    def test_update_schema_all_optional(self):
        """GIVEN an empty dict for AvisoUpdateSchema
        WHEN the schema is instantiated
        THEN it SHALL be valid with all fields None."""
        schema = AvisoUpdateSchema()
        assert schema.alcance is None
        assert schema.titulo is None
        assert schema.cuerpo is None

    def test_update_schema_extra_forbid(self):
        """GIVEN data with undeclared field
        WHEN AvisoUpdateSchema is instantiated
        THEN ValidationError SHALL be raised."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            AvisoUpdateSchema(campo_extra="test")

    def test_response_schema_from_attributes(self):
        """GIVEN AvisoResponseSchema
        WHEN created with from_attributes
        THEN it SHALL accept all fields."""
        schema = AvisoResponseSchema(
            id=uuid.uuid4(),
            alcance="Global",
            severidad="Info",
            titulo="Test",
            cuerpo="Body",
            inicio_en=datetime.now(timezone.utc),
            confirmado=True,
        )
        assert schema.confirmado is True
        assert schema.confirmado_at is None

    def test_confirmacion_response_schema(self):
        """GIVEN ConfirmacionResponseSchema
        WHEN instantiated
        THEN it SHALL have mensaje."""
        schema = ConfirmacionResponseSchema(mensaje="Lectura confirmada")
        assert schema.mensaje == "Lectura confirmada"


# ══════════════════════════════════════════════════════════════════════════════
# 9.3 — ORM model tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAvisoModel:
    """Suite: Aviso ORM model create, soft-delete."""

    async def _create_aviso(self, session: AsyncSession, **kwargs) -> Aviso:
        from app.repositories.aviso_repository import AvisoRepository
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(session)
        tenant = Tenant(name="Test Tenant", slug="test-tenant-aviso")
        await tenant_repo.create(tenant)

        usuario = await _crear_usuario(session, tenant.id)

        aviso = Aviso(
            tenant_id=tenant.id,
            alcance=kwargs.get("alcance", AlcanceAviso.GLOBAL),
            severidad=kwargs.get("severidad", SeveridadAviso.INFO),
            titulo=kwargs.get("titulo", "Aviso de prueba"),
            cuerpo=kwargs.get("cuerpo", "Cuerpo del aviso"),
            inicio_en=kwargs.get("inicio_en", datetime.now(timezone.utc)),
            fin_en=kwargs.get("fin_en"),
            orden=kwargs.get("orden", 0),
            activo=kwargs.get("activo", True),
            publicado_por=usuario.id,
            requiere_ack=kwargs.get("requiere_ack", False),
        )
        repo = AvisoRepository(session, tenant_id=tenant.id)
        return await repo.create(aviso), tenant.id

    async def test_create_minimal(self, test_session: AsyncSession):
        """GIVEN an Aviso with minimum required fields
        WHEN persisted to DB
        THEN it SHALL have a UUID PK, timestamps, and defaults."""
        aviso, _ = await self._create_aviso(test_session)
        assert aviso.id is not None
        assert isinstance(aviso.id, uuid.UUID)
        assert aviso.created_at is not None
        assert aviso.updated_at is not None
        assert aviso.deleted_at is None
        assert aviso.activo is True
        assert aviso.orden == 0

    async def test_soft_delete_preserves_record(self, test_session: AsyncSession):
        """GIVEN an Aviso record
        WHEN soft-deleted
        THEN deleted_at SHALL be set."""
        from app.repositories.aviso_repository import AvisoRepository

        aviso, tenant_id = await self._create_aviso(test_session)
        repo = AvisoRepository(test_session, tenant_id=tenant_id)
        await repo.soft_delete(aviso.id)
        deleted = await repo.get(aviso.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None


class TestAcknowledgmentAvisoModel:
    """Suite: AcknowledgmentAviso ORM model."""

    async def _setup(self, session: AsyncSession):
        from app.repositories.aviso_repository import AvisoRepository
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(session)
        tenant = Tenant(name="Ack Tenant", slug="ack-tenant")
        await tenant_repo.create(tenant)

        usuario = await _crear_usuario(session, tenant.id)

        aviso = Aviso(
            tenant_id=tenant.id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Ack aviso",
            cuerpo="Test ack",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
            requiere_ack=True,
        )
        repo = AvisoRepository(session, tenant_id=tenant.id)
        await repo.create(aviso)
        return aviso, tenant.id

    async def test_create_acknowledgment(self, test_session: AsyncSession):
        """GIVEN an aviso and a user
        WHEN an AcknowledgmentAviso is created
        THEN it SHALL have a UUID PK and confirmado_at set."""
        aviso, tenant_id = await self._setup(test_session)
        lector = await _crear_usuario(test_session, tenant_id)
        ack = AcknowledgmentAviso(
            aviso_id=aviso.id,
            usuario_id=lector.id,
            confirmado_at=datetime.now(timezone.utc),
        )
        test_session.add(ack)
        await test_session.flush()
        await test_session.refresh(ack)
        assert ack.id is not None
        assert isinstance(ack.id, uuid.UUID)
        assert ack.confirmado_at is not None

    async def test_unique_constraint_prevents_duplicate(self, test_session: AsyncSession):
        """GIVEN an acknowledgment record exists for (aviso_id, usuario_id)
        WHEN a second record with the same pair is created
        THEN the DB SHALL raise an integrity error."""
        from sqlalchemy.exc import IntegrityError

        aviso, tenant_id = await self._setup(test_session)
        lector = await _crear_usuario(test_session, tenant_id)
        usuario_id = lector.id
        ack1 = AcknowledgmentAviso(
            aviso_id=aviso.id,
            usuario_id=usuario_id,
            confirmado_at=datetime.now(timezone.utc),
        )
        test_session.add(ack1)
        await test_session.flush()

        ack2 = AcknowledgmentAviso(
            aviso_id=aviso.id,
            usuario_id=usuario_id,
            confirmado_at=datetime.now(timezone.utc),
        )
        test_session.add(ack2)
        with pytest.raises(IntegrityError):
            await test_session.flush()


# ══════════════════════════════════════════════════════════════════════════════
# 9.5 — Repository tests: CRUD, list_visibles, visibility filtering, ordering
# ══════════════════════════════════════════════════════════════════════════════


@pytest_asyncio.fixture
async def aviso_repo_fixture(test_session: AsyncSession):
    """Create a test tenant + user and return (AvisoRepository, tenant_id, usuario)."""
    from app.repositories.tenant import TenantRepository
    from app.models.tenant import Tenant

    tenant_repo = TenantRepository(test_session)
    tenant = Tenant(name="Repo Tenant", slug="repo-tenant-aviso")
    await tenant_repo.create(tenant)

    usuario = await _crear_usuario(test_session, tenant.id)

    from app.repositories.aviso_repository import AvisoRepository

    repo = AvisoRepository(test_session, tenant_id=tenant.id)
    return repo, tenant.id, usuario


class TestAvisoRepositoryCRUD:
    """Suite: Repository CRUD operations."""

    async def test_create_and_get(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an AvisoRepository
        WHEN an aviso is created and retrieved
        THEN the record SHALL match."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="CRUD test",
            cuerpo="CRUD body",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
        )
        created = await repo.create(aviso)
        retrieved = await repo.get(created.id)
        assert retrieved is not None
        assert retrieved.titulo == "CRUD test"

    async def test_cross_tenant_returns_none(self, test_session: AsyncSession):
        """GIVEN an aviso in tenant A
        WHEN repo scoped to tenant B calls get()
        THEN None SHALL be returned."""
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant

        tenant_repo = TenantRepository(test_session)
        tenant_a = Tenant(name="A", slug="cross-a")
        tenant_b = Tenant(name="B", slug="cross-b")
        await tenant_repo.create(tenant_a)
        await tenant_repo.create(tenant_b)

        usuario = await _crear_usuario(test_session, tenant_a.id)

        from app.repositories.aviso_repository import AvisoRepository

        repo_a = AvisoRepository(test_session, tenant_id=tenant_a.id)
        aviso = Aviso(
            tenant_id=tenant_a.id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Cross tenant",
            cuerpo="Test",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
        )
        created = await repo_a.create(aviso)

        repo_b = AvisoRepository(test_session, tenant_id=tenant_b.id)
        result = await repo_b.get(created.id)
        assert result is None


class TestAvisoRepositoryVisibility:
    """Suite: list_visibles visibility filtering."""

    async def test_global_avisos_always_visible(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN a Global aviso
        WHEN list_visibles is called with no materias/cohortes
        THEN the aviso SHALL be in the result."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Global notice",
            cuerpo="All users see this",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles()
        assert len(results) == 1
        assert results[0].titulo == "Global notice"

    async def test_por_materia_filtered_by_materia_ids(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN a PorMateria aviso for materia M1
        WHEN list_visibles with materia_ids=[M1]
        THEN it SHALL be included."""
        repo, tenant_id, usuario = aviso_repo_fixture
        materia = await _crear_materia(test_session, tenant_id)
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.POR_MATERIA,
            severidad=SeveridadAviso.INFO,
            titulo="Materia notice",
            cuerpo="Only materia users",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
            materia_id=materia.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles(materia_ids=[materia.id])
        assert len(results) == 1

    async def test_por_materia_excluded_without_materia(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN a PorMateria aviso
        WHEN list_visibles with no materia_ids
        THEN it SHALL NOT be included."""
        repo, tenant_id, usuario = aviso_repo_fixture
        materia = await _crear_materia(test_session, tenant_id)
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.POR_MATERIA,
            severidad=SeveridadAviso.INFO,
            titulo="Hidden materia",
            cuerpo="No materia match",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
            materia_id=materia.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles()
        assert len(results) == 0

    async def test_por_cohorte_filtered_by_cohorte_ids(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN a PorCohorte aviso for cohorte C1
        WHEN list_visibles with cohorte_ids=[C1]
        THEN it SHALL be included."""
        repo, tenant_id, usuario = aviso_repo_fixture
        carrera = await _crear_carrera(test_session, tenant_id)
        cohorte = await _crear_cohorte(test_session, tenant_id, carrera.id)
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.POR_COHORTE,
            severidad=SeveridadAviso.INFO,
            titulo="Cohorte notice",
            cuerpo="Only cohorte users",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
            cohorte_id=cohorte.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles(cohorte_ids=[cohorte.id])
        assert len(results) == 1

    async def test_out_of_window_excluded(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an aviso with inicio_en in the future
        WHEN list_visibles is called
        THEN it SHALL be excluded."""
        repo, tenant_id, usuario = aviso_repo_fixture
        future = datetime.now(timezone.utc) + timedelta(days=30)
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Future notice",
            cuerpo="Not yet visible",
            inicio_en=future,
            publicado_por=usuario.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles()
        assert len(results) == 0

    async def test_expired_aviso_excluded(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an aviso with fin_en in the past
        WHEN list_visibles is called
        THEN it SHALL be excluded."""
        repo, tenant_id, usuario = aviso_repo_fixture
        past = datetime.now(timezone.utc) - timedelta(days=30)
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Expired notice",
            cuerpo="No longer visible",
            inicio_en=past - timedelta(days=1),
            fin_en=past,
            publicado_por=usuario.id,
        )
        await repo.create(aviso)
        results = await repo.list_visibles()
        assert len(results) == 0

    async def test_inactive_aviso_excluded(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an aviso with activo=false
        WHEN list_visibles is called
        THEN it SHALL be excluded."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Inactive notice",
            cuerpo="Manually deactivated",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario.id,
            activo=False,
        )
        await repo.create(aviso)
        results = await repo.list_visibles()
        assert len(results) == 0

    async def test_critico_avisos_appear_first(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN avisos of different severities
        WHEN list_visibles is called
        THEN Critico avisos SHALL appear before Advertencia before Info."""
        repo, tenant_id, usuario = aviso_repo_fixture
        now = datetime.now(timezone.utc)

        info = Aviso(tenant_id=tenant_id, alcance=AlcanceAviso.GLOBAL, severidad=SeveridadAviso.INFO,
                     titulo="Info", cuerpo="Info body", inicio_en=now, publicado_por=usuario.id)
        critico = Aviso(tenant_id=tenant_id, alcance=AlcanceAviso.GLOBAL, severidad=SeveridadAviso.CRITICO,
                        titulo="Critico", cuerpo="Critico body", inicio_en=now, publicado_por=usuario.id)
        advertencia = Aviso(tenant_id=tenant_id, alcance=AlcanceAviso.GLOBAL, severidad=SeveridadAviso.ADVERTENCIA,
                            titulo="Advertencia", cuerpo="Advertencia body", inicio_en=now, publicado_por=usuario.id)

        await repo.create(info)
        await repo.create(critico)
        await repo.create(advertencia)

        results = await repo.list_visibles()
        assert len(results) == 3
        assert results[0].severidad == SeveridadAviso.CRITICO
        assert results[1].severidad == SeveridadAviso.ADVERTENCIA
        assert results[2].severidad == SeveridadAviso.INFO


# ══════════════════════════════════════════════════════════════════════════════
# 9.6 — Repository ack tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAvisoRepositoryAck:
    """Suite: Acknowledgment repository operations."""

    async def _setup(self, session, repo, tenant_id, usuario_publicador):
        aviso = Aviso(
            tenant_id=tenant_id,
            alcance=AlcanceAviso.GLOBAL,
            severidad=SeveridadAviso.INFO,
            titulo="Ack repo test",
            cuerpo="Test ack",
            inicio_en=datetime.now(timezone.utc),
            publicado_por=usuario_publicador.id,
            requiere_ack=True,
        )
        return await repo.create(aviso)

    async def test_confirmar_ack_creates_record(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an aviso
        WHEN confirmar_ack is called for a user
        THEN an AcknowledgmentAviso SHALL be created."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = await self._setup(test_session, repo, tenant_id, usuario)
        lector = await _crear_usuario(test_session, tenant_id)

        ack = await repo.confirmar_ack(aviso.id, lector.id)
        assert ack is not None
        assert ack.aviso_id == aviso.id
        assert ack.usuario_id == lector.id
        assert ack.confirmado_at is not None

    async def test_confirmar_ack_is_idempotent(self, test_session: AsyncSession, aviso_repo_fixture):
        """GIVEN an acknowledgment record exists
        WHEN confirmar_ack is called again with same params
        THEN the existing record SHALL be returned without error."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = await self._setup(test_session, repo, tenant_id, usuario)
        lector = await _crear_usuario(test_session, tenant_id)
        usuario_id = lector.id

        first = await repo.confirmar_ack(aviso.id, usuario_id)
        second = await repo.confirmar_ack(aviso.id, usuario_id)
        assert first.id == second.id

    async def test_get_ack_status_returns_none_for_unconfirmed(
            self, test_session: AsyncSession, aviso_repo_fixture,
    ):
        """GIVEN no acknowledgment exists
        WHEN get_ack_status is called
        THEN None SHALL be returned."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = await self._setup(test_session, repo, tenant_id, usuario)
        lector = await _crear_usuario(test_session, tenant_id)
        result = await repo.get_ack_status(aviso.id, lector.id)
        assert result is None

    async def test_get_ack_status_returns_record_for_confirmed(
            self, test_session: AsyncSession, aviso_repo_fixture,
    ):
        """GIVEN an acknowledgment exists
        WHEN get_ack_status is called
        THEN the record SHALL be returned."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = await self._setup(test_session, repo, tenant_id, usuario)
        lector = await _crear_usuario(test_session, tenant_id)
        usuario_id = lector.id
        await repo.confirmar_ack(aviso.id, usuario_id)
        result = await repo.get_ack_status(aviso.id, usuario_id)
        assert result is not None
        assert result.usuario_id == usuario_id

    async def test_count_acks_returns_correct_total(
            self, test_session: AsyncSession, aviso_repo_fixture,
    ):
        """GIVEN an aviso with multiple confirmations
        WHEN count_acks is called
        THEN the correct total SHALL be returned."""
        repo, tenant_id, usuario = aviso_repo_fixture
        aviso = await self._setup(test_session, repo, tenant_id, usuario)
        for _ in range(5):
            lector = await _crear_usuario(test_session, tenant_id)
            await repo.confirmar_ack(aviso.id, lector.id)
        count = await repo.count_acks(aviso.id)
        assert count == 5


# ══════════════════════════════════════════════════════════════════════════════
# 9.7 — Service tests
# ══════════════════════════════════════════════════════════════════════════════


@pytest_asyncio.fixture
async def aviso_service_fixture(test_session: AsyncSession):
    """Create a test tenant and return (AvisoService, tenant_id, usuario_id)."""
    from app.repositories.tenant import TenantRepository
    from app.models.tenant import Tenant

    tenant_repo = TenantRepository(test_session)
    tenant = Tenant(name="Service Tenant", slug="svc-tenant-aviso")
    await tenant_repo.create(tenant)

    usuario = await _crear_usuario(test_session, tenant.id)

    from app.services.aviso_service import AvisoService

    service = AvisoService(
        db=test_session,
        tenant_id=tenant.id,
        usuario_actual=usuario.id,
    )
    return service, tenant.id, usuario.id


class TestAvisoService:
    """Suite: AvisoService operations."""

    async def test_publicar_global_success(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN valid data for a Global aviso
        WHEN publicar is called
        THEN the aviso SHALL be persisted with audit entry."""
        service, tenant_id, usuario_id = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo="Service test",
            cuerpo="Service body",
            inicio_en=datetime.now(timezone.utc),
        )
        aviso = await service.publicar(schema)
        assert aviso.id is not None
        assert aviso.alcance == AlcanceAviso.GLOBAL
        assert aviso.publicado_por == usuario_id

    async def test_publicar_por_materia_requires_materia_id(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN a PorMateria aviso without materia_id
        WHEN publicar is called
        THEN ValueError SHALL be raised."""
        service, _, _ = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="PorMateria",
            severidad="Info",
            titulo="Bad materia",
            cuerpo="Missing materia_id",
            inicio_en=datetime.now(timezone.utc),
        )
        with pytest.raises(ValueError, match="materia_id es requerido"):
            await service.publicar(schema)

    async def test_publicar_por_cohorte_requires_cohorte_id(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN a PorCohorte aviso without cohorte_id
        WHEN publicar is called
        THEN ValueError SHALL be raised."""
        service, _, _ = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="PorCohorte",
            severidad="Info",
            titulo="Bad cohorte",
            cuerpo="Missing cohorte_id",
            inicio_en=datetime.now(timezone.utc),
        )
        with pytest.raises(ValueError, match="cohorte_id es requerido"):
            await service.publicar(schema)

    async def test_publicar_fin_en_before_inicio_en_raises(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN aviso with fin_en before inicio_en
        WHEN publicar is called
        THEN ValueError SHALL be raised."""
        service, _, _ = aviso_service_fixture
        now = datetime.now(timezone.utc)
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo="Bad dates",
            cuerpo="fin_en before inicio_en",
            inicio_en=now,
            fin_en=now - timedelta(hours=1),
        )
        with pytest.raises(ValueError, match="fin_en debe ser posterior"):
            await service.publicar(schema)

    async def test_actualizar_existing_aviso(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN an existing aviso
        WHEN actualizar is called with valid changes
        THEN the aviso SHALL be updated."""
        service, _, _ = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo="Original",
            cuerpo="Original body",
            inicio_en=datetime.now(timezone.utc),
        )
        aviso = await service.publicar(schema)

        update = AvisoUpdateSchema(titulo="Updated")
        updated = await service.actualizar(aviso.id, update)
        assert updated is not None
        assert updated.titulo == "Updated"

    async def test_actualizar_nonexistent_returns_none(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN a non-existent aviso UUID
        WHEN actualizar is called
        THEN None SHALL be returned."""
        service, _, _ = aviso_service_fixture
        update = AvisoUpdateSchema(titulo="Test")
        result = await service.actualizar(uuid.uuid4(), update)
        assert result is None

    async def test_eliminar_soft_deletes(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN an existing aviso
        WHEN eliminar is called
        THEN True SHALL be returned and deleted_at set."""
        service, _, _ = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo="To delete",
            cuerpo="Will be deleted",
            inicio_en=datetime.now(timezone.utc),
        )
        aviso = await service.publicar(schema)
        result = await service.eliminar(aviso.id)
        assert result is True

        # Verify soft-deleted
        from app.repositories.aviso_repository import AvisoRepository
        repo = AvisoRepository(service.session, tenant_id=service.tenant_id)
        deleted = await repo.get(aviso.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None

    async def test_obtener_returns_ack_status(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN an aviso that the user has confirmed
        WHEN obtener is called with incluir_ack_usuario_id
        THEN the result SHALL include confirmado=True."""
        service, _, usuario_id = aviso_service_fixture
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo="Ack status",
            cuerpo="Check ack",
            inicio_en=datetime.now(timezone.utc),
            requiere_ack=True,
        )
        aviso = await service.publicar(schema)
        await service.confirmar_lectura(aviso.id, usuario_id)

        result = await service.obtener(aviso.id, incluir_ack_usuario_id=usuario_id)
        assert result is not None
        assert result["confirmado"] is True
        assert result["confirmado_at"] is not None


# ══════════════════════════════════════════════════════════════════════════════
# 9.8 — Service confirmar_lectura tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAvisoServiceConfirmarLectura:
    """Suite: AvisoService.confirmar_lectura()."""

    async def _setup(self, service, **kwargs):
        schema = AvisoCreateSchema(
            alcance="Global",
            severidad="Info",
            titulo=kwargs.get("titulo", "Confirm test"),
            cuerpo=kwargs.get("cuerpo", "Test confirmation"),
            inicio_en=datetime.now(timezone.utc),
            requiere_ack=kwargs.get("requiere_ack", True),
        )
        return await service.publicar(schema)

    async def test_confirmar_success(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN an aviso that requires ack
        WHEN confirmar_lectura is called
        THEN a confirmation record SHALL be created."""
        service, _, usuario_id = aviso_service_fixture
        aviso = await self._setup(service)
        result = await service.confirmar_lectura(aviso.id, usuario_id)
        assert result["mensaje"] == "Lectura confirmada"

    async def test_confirmar_idempotent(self, test_session: AsyncSession, aviso_service_fixture):
        """GIVEN a confirmed aviso
        WHEN confirmar_lectura is called again
        THEN no error SHALL be raised."""
        service, _, usuario_id = aviso_service_fixture
        aviso = await self._setup(service)
        await service.confirmar_lectura(aviso.id, usuario_id)
        await service.confirmar_lectura(aviso.id, usuario_id)  # second call — should not raise

    async def test_confirmar_fails_for_no_ack_aviso(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN an aviso with requiere_ack=false
        WHEN confirmar_lectura is called
        THEN ValueError SHALL be raised."""
        service, _, usuario_id = aviso_service_fixture
        aviso = await self._setup(service, requiere_ack=False)
        with pytest.raises(ValueError, match="no requiere confirmación"):
            await service.confirmar_lectura(aviso.id, usuario_id)

    async def test_confirmar_fails_for_deleted_aviso(
            self, test_session: AsyncSession, aviso_service_fixture,
    ):
        """GIVEN a soft-deleted aviso
        WHEN confirmar_lectura is called
        THEN ValueError SHALL be raised."""
        service, _, usuario_id = aviso_service_fixture
        aviso = await self._setup(service)
        await service.eliminar(aviso.id)
        with pytest.raises(ValueError, match="no se puede confirmar"):
            await service.confirmar_lectura(aviso.id, usuario_id)


# ══════════════════════════════════════════════════════════════════════════════
# 9.9 — API integration tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAvisoAPI:
    """Suite: Full API integration tests."""

    # Override the async_client fixture to provide a proper user with permissions
    @pytest_asyncio.fixture
    async def aviso_api_client(self, test_session):
        """Create a FastAPI test client with appropriate overrides."""
        from app.core.dependencies import get_current_user, get_db
        from app.main import create_app
        from app.schemas.auth import CurrentUser

        app = create_app()

        # Create a tenant + user in DB for real permission checks
        from app.repositories.tenant import TenantRepository
        from app.models.tenant import Tenant
        from app.repositories.rol_repository import RolRepository
        from app.repositories.permiso_repository import PermisoRepository
        from app.repositories.rol_permiso_repository import RolPermisoRepository
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        tenant_repo = TenantRepository(test_session)
        tenant = Tenant(name="API Tenant", slug="api-tenant-aviso")
        await tenant_repo.create(tenant)

        # Create roles and permissions for the test user
        admin_role = Rol(nombre="ADMIN", descripcion="Administrator role")
        test_session.add(admin_role)
        await test_session.flush()

        # Ensure the required permissions exist
        permiso_publicar = Permiso(codigo="avisos:publicar", modulo="avisos", accion="publicar", descripcion="Publicar avisos")
        permiso_confirmar = Permiso(codigo="avisos:confirmar", modulo="avisos", accion="confirmar", descripcion="Confirmar avisos")
        test_session.add(permiso_publicar)
        test_session.add(permiso_confirmar)
        await test_session.flush()

        # Grant permissions to ADMIN role
        rp1 = RolPermiso(rol_id=admin_role.id, permiso_id=permiso_publicar.id, alcance="global")
        rp2 = RolPermiso(rol_id=admin_role.id, permiso_id=permiso_confirmar.id, alcance="global")
        test_session.add(rp1)
        test_session.add(rp2)
        await test_session.flush()

        # Create a real User in DB for FK integrity
        from app.models.user import User
        usuario_db = User(
            tenant_id=tenant.id,
            email="admin@test.com",
            email_hash="admin_api_hash",
            password_hash="hash",
            nombre="Admin",
            apellidos="Test",
        )
        test_session.add(usuario_db)
        await test_session.flush()

        dummy_user = CurrentUser(
            id=usuario_db.id,
            tenant_id=tenant.id,
            roles=["ADMIN"],
            email="admin@test.com",
            nombre="Admin",
            apellidos="Test",
        )

        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return dummy_user

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        from httpx import ASGITransport, AsyncClient
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client

    async def test_list_avisos_returns_200(self, aviso_api_client):
        """GIVEN an authenticated user
        WHEN GET /api/v1/avisos/ is called
        THEN status 200 and a JSON array SHALL be returned."""
        response = await aviso_api_client.get("/api/v1/avisos/")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_post_aviso_returns_201(self, aviso_api_client):
        """GIVEN a user with avisos:publicar
        WHEN POST /api/v1/avisos/ with valid data
        THEN status 201 and aviso with id SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "API test",
            "cuerpo": "API body",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
        }
        response = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["titulo"] == "API test"

    async def test_get_aviso_by_id_returns_200(self, aviso_api_client):
        """GIVEN a published aviso
        WHEN GET /api/v1/avisos/{id} is called
        THEN status 200 and aviso data SHALL be returned."""
        # First create one
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Get test",
            "cuerpo": "Get body",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        response = await aviso_api_client.get(f"/api/v1/avisos/{aviso_id}")
        assert response.status_code == 200
        assert response.json()["id"] == aviso_id

    async def test_get_aviso_by_nonexistent_id_returns_404(self, aviso_api_client):
        """GIVEN a non-existent UUID
        WHEN GET /api/v1/avisos/{id} is called
        THEN status 404 SHALL be returned."""
        response = await aviso_api_client.get(f"/api/v1/avisos/{uuid.uuid4()}")
        assert response.status_code == 404

    async def test_put_aviso_updates(self, aviso_api_client):
        """GIVEN a published aviso
        WHEN PUT /api/v1/avisos/{id} with valid data
        THEN status 200 and updated fields SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Put test",
            "cuerpo": "Original",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        update = {"titulo": "Updated title"}
        response = await aviso_api_client.put(f"/api/v1/avisos/{aviso_id}", json=update)
        assert response.status_code == 200
        assert response.json()["titulo"] == "Updated title"

    async def test_delete_aviso_returns_204(self, aviso_api_client):
        """GIVEN a published aviso
        WHEN DELETE /api/v1/avisos/{id}
        THEN status 204 SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Delete test",
            "cuerpo": "To be deleted",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        response = await aviso_api_client.delete(f"/api/v1/avisos/{aviso_id}")
        assert response.status_code == 204

    async def test_delete_aviso_nonexistent_returns_404(self, aviso_api_client):
        """GIVEN a non-existent aviso
        WHEN DELETE /api/v1/avisos/{id}
        THEN status 404 SHALL be returned."""
        response = await aviso_api_client.delete(f"/api/v1/avisos/{uuid.uuid4()}")
        assert response.status_code == 404

    async def test_confirmar_aviso_returns_200(self, aviso_api_client):
        """GIVEN an aviso that requires ack
        WHEN POST /api/v1/avisos/{id}/confirmar
        THEN status 200 with mensaje SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Confirm test",
            "cuerpo": "To confirm",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
            "requiere_ack": True,
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        response = await aviso_api_client.post(f"/api/v1/avisos/{aviso_id}/confirmar")
        assert response.status_code == 200
        assert response.json()["mensaje"] == "Lectura confirmada"

    async def test_confirmar_aviso_is_idempotent(self, aviso_api_client):
        """GIVEN a confirmed aviso
        WHEN POST /api/v1/avisos/{id}/confirmar is called twice
        THEN both calls SHALL return 200."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Idempotent",
            "cuerpo": "Confirm twice",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
            "requiere_ack": True,
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        resp1 = await aviso_api_client.post(f"/api/v1/avisos/{aviso_id}/confirmar")
        resp2 = await aviso_api_client.post(f"/api/v1/avisos/{aviso_id}/confirmar")
        assert resp1.status_code == 200
        assert resp2.status_code == 200

    async def test_confirmar_without_ack_returns_400(self, aviso_api_client):
        """GIVEN an aviso without requiere_ack
        WHEN POST /api/v1/avisos/{id}/confirmar
        THEN status 400 SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "No ack",
            "cuerpo": "Does not require ack",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
            "requiere_ack": False,
        }
        create_resp = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        aviso_id = create_resp.json()["id"]

        response = await aviso_api_client.post(f"/api/v1/avisos/{aviso_id}/confirmar")
        assert response.status_code == 400

    async def test_confirmar_nonexistent_aviso_returns_404(self, aviso_api_client):
        """GIVEN a non-existent aviso
        WHEN POST /api/v1/avisos/{id}/confirmar
        THEN status 404 SHALL be returned."""
        response = await aviso_api_client.post(f"/api/v1/avisos/{uuid.uuid4()}/confirmar")
        assert response.status_code == 404

    async def test_aviso_extra_fields_returns_422(self, aviso_api_client):
        """GIVEN a POST with undeclared field
        WHEN POST /api/v1/avisos/
        THEN status 422 SHALL be returned."""
        payload = {
            "alcance": "Global",
            "severidad": "Info",
            "titulo": "Test",
            "cuerpo": "Body",
            "inicio_en": datetime.now(timezone.utc).isoformat(),
            "campo_extra": "no deberia estar",
        }
        response = await aviso_api_client.post("/api/v1/avisos/", json=payload)
        assert response.status_code == 422

    async def test_aviso_endpoint_returns_401_without_auth(self):
        """GIVEN no authentication
        WHEN GET /api/v1/avisos/
        THEN status 401 SHALL be returned."""
        from app.main import create_app
        from httpx import ASGITransport, AsyncClient

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/avisos/")
            assert response.status_code == 401

    async def test_aviso_audit_constants_importable(self):
        """GIVEN the audit_service module
        WHEN importing AUDIT_AVISO_PUBLICAR and AUDIT_AVISO_CONFIRMAR
        THEN they SHALL have the correct values."""
        from app.services.audit_service import (
            AUDIT_AVISO_CONFIRMAR,
            AUDIT_AVISO_PUBLICAR,
        )
        assert AUDIT_AVISO_PUBLICAR == "AVISO_PUBLICAR"
        assert AUDIT_AVISO_CONFIRMAR == "AVISO_CONFIRMAR"


# ══════════════════════════════════════════════════════════════════════════════
# 9.4 — Migration tests  (MUST be last — modifies schema with raw DDL)
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.skip(reason="Moved to test_migration_012.py — needs isolated session")
def test_migration_012_applies_and_rolls_back():
    """Placeholder — migration test is in test_migration_012.py."""
