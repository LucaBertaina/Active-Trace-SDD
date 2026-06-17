"""Tests for C-06 Estructura Académica — models, repositories, services, and API.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Models tested: Carrera, Cohorte, Materia.
All DB tests use a real PostgreSQL instance via the ``test_session`` fixture.
"""

from __future__ import annotations

import uuid
from datetime import date

import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

# Import models so Base.metadata registers their tables for DDL setup
from app.models.carrera import Carrera  # noqa: F401, E402
from app.models.cohorte import Cohorte  # noqa: F401, E402
from app.models.materia import Materia  # noqa: F401, E402
from app.models.enums import EstadoEntidad  # noqa: F401, E402
from app.models.tenant import Tenant  # noqa: F401, E402


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_tenant(session: AsyncSession, slug: str = "test-uni") -> Tenant:
    """Create and flush a test tenant."""
    tenant = Tenant(name="Test University", slug=slug)
    session.add(tenant)
    await session.flush()
    return tenant


# ══════════════════════════════════════════════════════════════════════════════
# 2. Carrera Model (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCarreraModel:
    """Suite: Carrera ORM model — academic program."""

    def test_carrera_has_required_fields(self):
        """GIVEN the Carrera model
        WHEN its columns are inspected
        THEN it has id, tenant_id, codigo, nombre, estado, and timestamps."""
        mapper = inspect(Carrera)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "codigo" in col_names
        assert "nombre" in col_names
        assert "estado" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    # ── Task 2.1 RED / 2.2 GREEN ───────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_creation(self, test_session: AsyncSession):
        """WHEN a Carrera is created with codigo and nombre
        THEN id is UUID, codigo and nombre match, estado defaults to ACTIVA."""
        tenant = await _seed_tenant(test_session)

        carrera = Carrera(
            tenant_id=tenant.id,
            codigo="TUPAD",
            nombre="Tecnicatura Universitaria en Programación y Administración de Datos",
        )
        assert isinstance(carrera.id, uuid.UUID)
        test_session.add(carrera)
        await test_session.flush()
        await test_session.refresh(carrera)

        assert carrera.codigo == "TUPAD"
        assert carrera.nombre == "Tecnicatura Universitaria en Programación y Administración de Datos"
        assert carrera.estado == EstadoEntidad.ACTIVA
        assert carrera.created_at is not None
        assert carrera.updated_at is not None

    # ── Task 2.3 TRIANGULATE ───────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_codigo_unique_per_tenant(self, test_session: AsyncSession):
        """WHEN two carreras have the same codigo in the same tenant
        THEN the second raises IntegrityError."""
        tenant = await _seed_tenant(test_session, slug="test-uq")

        carrera_a = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera_a)
        await test_session.flush()

        carrera_b = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD Dupe")
        test_session.add(carrera_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_same_codigo_different_tenant_ok(self, test_session: AsyncSession):
        """WHEN two carreras have the same codigo in DIFFERENT tenants
        THEN both are created successfully."""
        tenant_a = await _seed_tenant(test_session, slug="tenant-a")
        tenant_b = await _seed_tenant(test_session, slug="tenant-b")

        carrera_a = Carrera(tenant_id=tenant_a.id, codigo="LIC_SE", nombre="Licenciatura en Sistemas")
        carrera_b = Carrera(tenant_id=tenant_b.id, codigo="LIC_SE", nombre="Licenciatura en Sistemas")
        test_session.add_all([carrera_a, carrera_b])
        await test_session.flush()  # Should not raise

    # ── Task 2.4 ───────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_default_estado(self, test_session: AsyncSession):
        """WHEN a Carrera is created without specifying estado
        THEN estado defaults to ACTIVA."""
        tenant = await _seed_tenant(test_session, slug="test-default")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="Test")
        test_session.add(carrera)
        await test_session.flush()
        await test_session.refresh(carrera)

        assert carrera.estado == EstadoEntidad.ACTIVA


# ══════════════════════════════════════════════════════════════════════════════
# 3. Carrera Repository (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCarreraRepository:
    """Suite: CarreraRepository — tenant-scoped CRUD."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_repository_create_and_get(self, test_session: AsyncSession):
        """GIVEN a Carrera created via repository
        WHEN retrieved by get(id)
        THEN the data matches."""
        from app.repositories.carrera_repository import CarreraRepository

        tenant = await _seed_tenant(test_session)
        repo = CarreraRepository(test_session, tenant_id=tenant.id)

        carrera = Carrera(
            tenant_id=tenant.id, codigo="TUPAD",
            nombre="Tecnicatura Universitaria",
        )
        created = await repo.create(carrera)
        assert created.id is not None
        assert created.codigo == "TUPAD"

        found = await repo.get(created.id)
        assert found is not None
        assert found.codigo == "TUPAD"
        assert found.nombre == "Tecnicatura Universitaria"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_repository_get_all(self, test_session: AsyncSession):
        """GIVEN multiple carreras in the same tenant
        WHEN get_many() is called
        THEN all are returned."""
        from app.repositories.carrera_repository import CarreraRepository

        tenant = await _seed_tenant(test_session, slug="rep-all")
        repo = CarreraRepository(test_session, tenant_id=tenant.id)

        c1 = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        c2 = Carrera(tenant_id=tenant.id, codigo="LIC_SE", nombre="LIC SE")
        test_session.add_all([c1, c2])
        await test_session.flush()

        results = await repo.get_many()
        assert len(results) == 2
        codigos = {r.codigo for r in results}
        assert "TUPAD" in codigos
        assert "LIC_SE" in codigos

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_repository_tenant_isolation(self, test_session: AsyncSession):
        """GIVEN carreras in two different tenants
        WHEN get_many() is called for tenant A
        THEN only tenant A's carreras are returned."""
        from app.repositories.carrera_repository import CarreraRepository

        tenant_a = await _seed_tenant(test_session, slug="iso-a")
        tenant_b = await _seed_tenant(test_session, slug="iso-b")

        repo_a = CarreraRepository(test_session, tenant_id=tenant_a.id)

        # Carrera in tenant A
        c_a = Carrera(tenant_id=tenant_a.id, codigo="TUPAD", nombre="TUPAD")
        # Carrera in tenant B
        c_b = Carrera(tenant_id=tenant_b.id, codigo="LIC_SE", nombre="LIC SE")
        test_session.add_all([c_a, c_b])
        await test_session.flush()

        results = await repo_a.get_many()
        assert len(results) == 1
        assert results[0].codigo == "TUPAD"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_repository_soft_delete(self, test_session: AsyncSession):
        """WHEN soft_delete() is called on a carrera
        THEN deleted_at is set and the carrera is excluded from normal queries."""
        from app.repositories.carrera_repository import CarreraRepository

        tenant = await _seed_tenant(test_session, slug="rep-sd")
        repo = CarreraRepository(test_session, tenant_id=tenant.id)

        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        await repo.create(carrera)

        await repo.soft_delete(carrera.id)
        await test_session.flush()

        # Should not be found in normal query
        found = await repo.get(carrera.id)
        assert found is None

        # Should be found with include_deleted=True
        found_deleted = await repo.get(carrera.id, include_deleted=True)
        assert found_deleted is not None
        assert found_deleted.deleted_at is not None


# ══════════════════════════════════════════════════════════════════════════════
# 4. Carrera Service (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCarreraService:
    """Suite: CarreraService — validation and business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_service_crear(self, test_session: AsyncSession):
        """WHEN crear() is called with valid data
        THEN the carrera is created and returned with an id."""
        from app.services.carrera_service import CarreraService
        from app.schemas.estructura_academica import CarreraCreate

        tenant = await _seed_tenant(test_session)
        service = CarreraService(test_session, tenant_id=tenant.id)

        data = CarreraCreate(codigo="TUPAD", nombre="Tecnicatura Universitaria")
        carrera = await service.crear(data)

        assert carrera.id is not None
        assert carrera.codigo == "TUPAD"
        assert carrera.nombre == "Tecnicatura Universitaria"
        assert carrera.estado == EstadoEntidad.ACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_service_crear_duplicate_raises(self, test_session: AsyncSession):
        """WHEN crear() is called with a duplicate codigo in the same tenant
        THEN ValueError is raised."""
        from app.services.carrera_service import CarreraService
        from app.schemas.estructura_academica import CarreraCreate

        tenant = await _seed_tenant(test_session, slug="svc-dupe")
        service = CarreraService(test_session, tenant_id=tenant.id)

        data = CarreraCreate(codigo="TUPAD", nombre="Original")
        await service.crear(data)

        dupe = CarreraCreate(codigo="TUPAD", nombre="Duplicate")
        with pytest.raises(ValueError, match="Ya existe"):
            await service.crear(dupe)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_service_desactivar_sets_inactive(self, test_session: AsyncSession):
        """WHEN desactivar() is called on an active carrera
        THEN estado is set to INACTIVA."""
        from app.services.carrera_service import CarreraService
        from app.schemas.estructura_academica import CarreraCreate

        tenant = await _seed_tenant(test_session, slug="svc-des")
        service = CarreraService(test_session, tenant_id=tenant.id)

        data = CarreraCreate(codigo="TUPAD", nombre="To deactivate")
        carrera = await service.crear(data)

        desactivada = await service.desactivar(carrera.id)
        assert desactivada.estado == EstadoEntidad.INACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_service_obtener_not_found(self, test_session: AsyncSession):
        """WHEN obtener() is called with a non-existent id
        THEN HTTPException 404 is raised."""
        from fastapi import HTTPException
        from app.services.carrera_service import CarreraService

        tenant = await _seed_tenant(test_session, slug="svc-404")
        service = CarreraService(test_session, tenant_id=tenant.id)

        with pytest.raises(HTTPException) as exc_info:
            await service.obtener(uuid.uuid4())
        assert exc_info.value.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_service_desactivar_con_cohortes_activas(self, test_session: AsyncSession):
        """WHEN desactivar() is called on a carrera with active cohorts
        THEN ValueError is raised."""
        from app.services.carrera_service import CarreraService
        from app.schemas.estructura_academica import CarreraCreate, CohorteCreate

        tenant = await _seed_tenant(test_session, slug="svc-cohorte-block")
        service = CarreraService(test_session, tenant_id=tenant.id)

        data = CarreraCreate(codigo="TUPAD", nombre="With Cohorts")
        carrera = await service.crear(data)

        # Create an active cohort for this carrera
        from app.services.cohorte_service import CohorteService
        from app.schemas.estructura_academica import CohorteCreate

        coh_service = CohorteService(test_session, tenant_id=tenant.id)
        coh_data = CohorteCreate(
            carrera_id=carrera.id,
            nombre="AGO-2025",
            anio=2025,
            vig_desde=date(2025, 8, 1),
        )
        await coh_service.crear(coh_data)

        # Now try to deactivate the carrera
        with pytest.raises(ValueError, match="cohortes activas"):
            await service.desactivar(carrera.id)


# ══════════════════════════════════════════════════════════════════════════════
# 5. Carrera Schemas
# ══════════════════════════════════════════════════════════════════════════════


class TestCarreraSchemas:
    """Suite: Carrera Pydantic schemas — validation and serialization."""

    def test_carrera_create_valid(self):
        """GIVEN valid CarreraCreate data
        WHEN validated
        THEN the schema populates correctly."""
        from app.schemas.estructura_academica import CarreraCreate

        data = CarreraCreate(codigo="TUPAD", nombre="Test")
        assert data.codigo == "TUPAD"
        assert data.nombre == "Test"

    def test_carrera_create_rejects_extra_fields(self):
        """WHEN CarreraCreate receives extra fields
        THEN validation error is raised."""
        from pydantic import ValidationError
        from app.schemas.estructura_academica import CarreraCreate

        with pytest.raises(ValidationError):
            CarreraCreate(codigo="TUPAD", nombre="Test", extra_field="nope")

    def test_carrera_update_rejects_extra_fields(self):
        """WHEN CarreraUpdate receives extra fields
        THEN validation error is raised."""
        from pydantic import ValidationError
        from app.schemas.estructura_academica import CarreraUpdate

        with pytest.raises(ValidationError):
            CarreraUpdate(nombre="Updated", extra_field="nope")

    def test_carrera_response_from_attributes(self):
        """WHEN CarreraResponse is created from ORM attributes
        THEN it serializes correctly."""
        from app.schemas.estructura_academica import CarreraResponse
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        response = CarreraResponse(
            id=uuid.uuid4(),
            codigo="TUPAD",
            nombre="Test",
            estado="ACTIVA",
            created_at=now,
            updated_at=now,
        )
        assert response.codigo == "TUPAD"
        assert response.estado == "ACTIVA"


# ══════════════════════════════════════════════════════════════════════════════
# 6. Cohorte Model (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCohorteModel:
    """Suite: Cohorte ORM model — cohort/class group."""

    def test_cohorte_has_required_fields(self):
        """GIVEN the Cohorte model
        WHEN its columns are inspected
        THEN it has id, tenant_id, carrera_id, nombre, anio, vig_desde, vig_hasta, estado, and timestamps."""
        mapper = inspect(Cohorte)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "carrera_id" in col_names
        assert "nombre" in col_names
        assert "anio" in col_names
        assert "vig_desde" in col_names
        assert "vig_hasta" in col_names
        assert "estado" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    # ── Task 6.1 RED / 6.2 GREEN ───────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_creation(self, test_session: AsyncSession):
        """WHEN a Cohorte is created with valid data
        THEN id is UUID, all fields match."""
        tenant = await _seed_tenant(test_session, slug="coh-create")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera)
        await test_session.flush()

        cohorte = Cohorte(
            tenant_id=tenant.id,
            carrera_id=carrera.id,
            nombre="AGO-2025",
            anio=2025,
            vig_desde=date(2025, 8, 1),
        )
        assert isinstance(cohorte.id, uuid.UUID)
        test_session.add(cohorte)
        await test_session.flush()
        await test_session.refresh(cohorte)

        assert cohorte.nombre == "AGO-2025"
        assert cohorte.anio == 2025
        assert cohorte.vig_desde == date(2025, 8, 1)
        assert cohorte.vig_hasta is None
        assert cohorte.estado == EstadoEntidad.ACTIVA
        assert cohorte.created_at is not None

    # ── Task 6.3 TRIANGULATE ───────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_nombre_unique_per_carrera(self, test_session: AsyncSession):
        """WHEN two cohortes have the same nombre in the same tenant+carrera
        THEN the second raises IntegrityError."""
        tenant = await _seed_tenant(test_session, slug="coh-uq")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera)
        await test_session.flush()

        c_a = Cohorte(tenant_id=tenant.id, carrera_id=carrera.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add(c_a)
        await test_session.flush()

        c_b = Cohorte(tenant_id=tenant.id, carrera_id=carrera.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add(c_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_same_nombre_different_carrera_ok(self, test_session: AsyncSession):
        """WHEN two cohortes have the same nombre in DIFFERENT carreras
        THEN both are created successfully."""
        tenant = await _seed_tenant(test_session, slug="coh-diff")
        c1 = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        c2 = Carrera(tenant_id=tenant.id, codigo="LIC_SE", nombre="LIC SE")
        test_session.add_all([c1, c2])
        await test_session.flush()

        coh_a = Cohorte(tenant_id=tenant.id, carrera_id=c1.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        coh_b = Cohorte(tenant_id=tenant.id, carrera_id=c2.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add_all([coh_a, coh_b])
        await test_session.flush()  # Should not raise

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_vig_hasta_nullable(self, test_session: AsyncSession):
        """WHEN a Cohorte is created without vig_hasta
        THEN vig_hasta is NULL."""
        tenant = await _seed_tenant(test_session, slug="coh-null")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera)
        await test_session.flush()

        cohorte = Cohorte(tenant_id=tenant.id, carrera_id=carrera.id, nombre="OPEN", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add(cohorte)
        await test_session.flush()
        await test_session.refresh(cohorte)
        assert cohorte.vig_hasta is None

    # ── Task 6.4 ───────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_requires_carrera_fk(self, test_session: AsyncSession):
        """WHEN a Cohorte is created with a non-existent carrera_id
        THEN IntegrityError is raised (FK violation)."""
        tenant = await _seed_tenant(test_session, slug="coh-fk")
        fake_id = uuid.uuid4()
        cohorte = Cohorte(tenant_id=tenant.id, carrera_id=fake_id, nombre="TEST", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add(cohorte)
        with pytest.raises(IntegrityError):
            await test_session.flush()


# ══════════════════════════════════════════════════════════════════════════════
# 7. Cohorte Repository (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCohorteRepository:
    """Suite: CohorteRepository — tenant-scoped CRUD."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_repository_create_and_get_by_carrera(self, test_session: AsyncSession):
        """GIVEN cohortes created via repository
        WHEN get_by_carrera() is called
        THEN only cohortes for that carrera are returned."""
        from app.repositories.cohorte_repository import CohorteRepository

        tenant = await _seed_tenant(test_session, slug="coh-repo")
        repo = CohorteRepository(test_session, tenant_id=tenant.id)

        c1 = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        c2 = Carrera(tenant_id=tenant.id, codigo="LIC_SE", nombre="LIC SE")
        test_session.add_all([c1, c2])
        await test_session.flush()

        coh1 = Cohorte(tenant_id=tenant.id, carrera_id=c1.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        coh2 = Cohorte(tenant_id=tenant.id, carrera_id=c2.id, nombre="MAR-2026", anio=2026, vig_desde=date(2026, 3, 1))
        await repo.create(coh1)
        await repo.create(coh2)

        results = await repo.get_by_carrera(c1.id)
        assert len(results) == 1
        assert results[0].nombre == "AGO-2025"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_repository_tenant_isolation(self, test_session: AsyncSession):
        """GIVEN cohortes in two different tenants
        WHEN get_many() is called for tenant A
        THEN only tenant A's cohortes are returned."""
        from app.repositories.cohorte_repository import CohorteRepository

        tenant_a = await _seed_tenant(test_session, slug="coh-iso-a")
        tenant_b = await _seed_tenant(test_session, slug="coh-iso-b")

        repo_a = CohorteRepository(test_session, tenant_id=tenant_a.id)

        ca = Carrera(tenant_id=tenant_a.id, codigo="TUPAD", nombre="TUPAD")
        cb = Carrera(tenant_id=tenant_b.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add_all([ca, cb])
        await test_session.flush()

        coh_a = Cohorte(tenant_id=tenant_a.id, carrera_id=ca.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        coh_b = Cohorte(tenant_id=tenant_b.id, carrera_id=cb.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        test_session.add_all([coh_a, coh_b])
        await test_session.flush()

        results = await repo_a.get_many()
        assert len(results) == 1
        assert results[0].carrera_id == ca.id


# ══════════════════════════════════════════════════════════════════════════════
# 8. Cohorte Service (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestCohorteService:
    """Suite: CohorteService — validation and business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_service_crear_con_carrera_activa(self, test_session: AsyncSession):
        """WHEN crear() is called with valid data for an active carrera
        THEN the cohorte is created successfully."""
        from app.services.cohorte_service import CohorteService
        from app.schemas.estructura_academica import CohorteCreate

        tenant = await _seed_tenant(test_session, slug="coh-svc")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera)
        await test_session.flush()

        service = CohorteService(test_session, tenant_id=tenant.id)
        data = CohorteCreate(
            carrera_id=carrera.id,
            nombre="AGO-2025",
            anio=2025,
            vig_desde=date(2025, 8, 1),
        )
        cohorte = await service.crear(data)

        assert cohorte.id is not None
        assert cohorte.nombre == "AGO-2025"
        assert cohorte.estado == EstadoEntidad.ACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_service_crear_con_carrera_inactiva_raises(self, test_session: AsyncSession):
        """WHEN crear() is called for an inactive carrera
        THEN ValueError is raised."""
        from app.services.cohorte_service import CohorteService
        from app.schemas.estructura_academica import CohorteCreate

        tenant = await _seed_tenant(test_session, slug="coh-inact")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD", estado=EstadoEntidad.INACTIVA)
        test_session.add(carrera)
        await test_session.flush()

        service = CohorteService(test_session, tenant_id=tenant.id)
        data = CohorteCreate(
            carrera_id=carrera.id,
            nombre="AGO-2025",
            anio=2025,
            vig_desde=date(2025, 8, 1),
        )
        with pytest.raises(ValueError, match="carrera inactiva"):
            await service.crear(data)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_service_desactivar(self, test_session: AsyncSession):
        """WHEN desactivar() is called on an active cohorte
        THEN estado is set to INACTIVA."""
        from app.services.cohorte_service import CohorteService
        from app.schemas.estructura_academica import CohorteCreate

        tenant = await _seed_tenant(test_session, slug="coh-des")
        carrera = Carrera(tenant_id=tenant.id, codigo="TUPAD", nombre="TUPAD")
        test_session.add(carrera)
        await test_session.flush()

        service = CohorteService(test_session, tenant_id=tenant.id)
        data = CohorteCreate(carrera_id=carrera.id, nombre="AGO-2025", anio=2025, vig_desde=date(2025, 8, 1))
        cohorte = await service.crear(data)

        desactivada = await service.desactivar(cohorte.id)
        assert desactivada.estado == EstadoEntidad.INACTIVA


# ══════════════════════════════════════════════════════════════════════════════
# 9. Cohorte Schemas
# ══════════════════════════════════════════════════════════════════════════════


class TestCohorteSchemas:
    """Suite: Cohorte Pydantic schemas — validation and serialization."""

    def test_cohorte_create_rejects_extra_fields(self):
        """WHEN CohorteCreate receives extra fields
        THEN validation error is raised."""
        from pydantic import ValidationError
        from app.schemas.estructura_academica import CohorteCreate

        with pytest.raises(ValidationError):
            CohorteCreate(
                carrera_id=uuid.uuid4(), nombre="AGO-2025",
                anio=2025, vig_desde=date(2025, 8, 1),
                extra_field="nope",
            )

    def test_cohorte_response_from_attributes(self):
        """WHEN CohorteResponse is created from ORM attributes
        THEN it serializes correctly."""
        from app.schemas.estructura_academica import CohorteResponse
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        response = CohorteResponse(
            id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            nombre="AGO-2025",
            anio=2025,
            vig_desde=date(2025, 8, 1),
            vig_hasta=None,
            estado="ACTIVA",
            created_at=now,
            updated_at=now,
        )
        assert response.nombre == "AGO-2025"
        assert response.estado == "ACTIVA"
        assert response.vig_hasta is None


# ══════════════════════════════════════════════════════════════════════════════
# 10. Materia Model (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestMateriaModel:
    """Suite: Materia ORM model — subject catalogue."""

    def test_materia_has_required_fields(self):
        """GIVEN the Materia model
        WHEN its columns are inspected
        THEN it has id, tenant_id, codigo, nombre, estado, and timestamps."""
        mapper = inspect(Materia)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "codigo" in col_names
        assert "nombre" in col_names
        assert "estado" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_creation(self, test_session: AsyncSession):
        """WHEN a Materia is created with codigo and nombre
        THEN id is UUID, codigo and nombre match, estado defaults to ACTIVA."""
        tenant = await _seed_tenant(test_session, slug="mat-create")

        materia = Materia(tenant_id=tenant.id, codigo="PROG_I", nombre="Programacion I")
        assert isinstance(materia.id, uuid.UUID)
        test_session.add(materia)
        await test_session.flush()
        await test_session.refresh(materia)

        assert materia.codigo == "PROG_I"
        assert materia.nombre == "Programacion I"
        assert materia.estado == EstadoEntidad.ACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_codigo_unique_per_tenant(self, test_session: AsyncSession):
        """WHEN two materias have the same codigo in the same tenant
        THEN the second raises IntegrityError."""
        tenant = await _seed_tenant(test_session, slug="mat-uq")
        m_a = Materia(tenant_id=tenant.id, codigo="PROG_I", nombre="Prog I")
        test_session.add(m_a)
        await test_session.flush()

        m_b = Materia(tenant_id=tenant.id, codigo="PROG_I", nombre="Prog I Dupe")
        test_session.add(m_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_same_codigo_different_tenant_ok(self, test_session: AsyncSession):
        """WHEN two materias have the same codigo in DIFFERENT tenants
        THEN both are created successfully."""
        t_a = await _seed_tenant(test_session, slug="mat-t-a")
        t_b = await _seed_tenant(test_session, slug="mat-t-b")

        m_a = Materia(tenant_id=t_a.id, codigo="PROG_I", nombre="Prog I")
        m_b = Materia(tenant_id=t_b.id, codigo="PROG_I", nombre="Prog I")
        test_session.add_all([m_a, m_b])
        await test_session.flush()  # Should not raise


# ══════════════════════════════════════════════════════════════════════════════
# 11. Materia Repository (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestMateriaRepository:
    """Suite: MateriaRepository — tenant-scoped CRUD."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_repository_find_by_codigo(self, test_session: AsyncSession):
        """GIVEN a materia exists
        WHEN find_by_codigo() is called
        THEN the matching materia is returned."""
        from app.repositories.materia_repository import MateriaRepository

        tenant = await _seed_tenant(test_session, slug="mat-repo")
        repo = MateriaRepository(test_session, tenant_id=tenant.id)

        materia = Materia(tenant_id=tenant.id, codigo="PROG_I", nombre="Programacion I")
        await repo.create(materia)

        found = await repo.find_by_codigo("PROG_I")
        assert found is not None
        assert found.codigo == "PROG_I"
        assert found.nombre == "Programacion I"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_repository_tenant_isolation(self, test_session: AsyncSession):
        """GIVEN materias in two different tenants
        WHEN find_by_codigo() is called in tenant A
        THEN the materia from tenant B is NOT visible."""
        from app.repositories.materia_repository import MateriaRepository

        tenant_a = await _seed_tenant(test_session, slug="mat-iso-a")
        tenant_b = await _seed_tenant(test_session, slug="mat-iso-b")

        repo_a = MateriaRepository(test_session, tenant_id=tenant_a.id)

        m_a = Materia(tenant_id=tenant_a.id, codigo="PROG_I", nombre="Prog I")
        m_b = Materia(tenant_id=tenant_b.id, codigo="PROG_I", nombre="Prog I from B")
        test_session.add_all([m_a, m_b])
        await test_session.flush()

        found = await repo_a.find_by_codigo("PROG_I")
        assert found is not None
        assert found.nombre == "Prog I"  # Tenant A's version, not B's


# ══════════════════════════════════════════════════════════════════════════════
# 12. Materia Service (TDD)
# ══════════════════════════════════════════════════════════════════════════════


class TestMateriaService:
    """Suite: MateriaService — validation and business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_service_crear(self, test_session: AsyncSession):
        """WHEN crear() is called with valid data
        THEN the materia is created and returned with an id."""
        from app.services.materia_service import MateriaService
        from app.schemas.estructura_academica import MateriaCreate

        tenant = await _seed_tenant(test_session, slug="mat-svc")
        service = MateriaService(test_session, tenant_id=tenant.id)

        data = MateriaCreate(codigo="PROG_I", nombre="Programacion I")
        materia = await service.crear(data)

        assert materia.id is not None
        assert materia.codigo == "PROG_I"
        assert materia.nombre == "Programacion I"
        assert materia.estado == EstadoEntidad.ACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_service_crear_duplicate_raises(self, test_session: AsyncSession):
        """WHEN crear() is called with a duplicate codigo in the same tenant
        THEN ValueError is raised."""
        from app.services.materia_service import MateriaService
        from app.schemas.estructura_academica import MateriaCreate

        tenant = await _seed_tenant(test_session, slug="mat-dupe")
        service = MateriaService(test_session, tenant_id=tenant.id)

        data = MateriaCreate(codigo="PROG_I", nombre="Original")
        await service.crear(data)

        dupe = MateriaCreate(codigo="PROG_I", nombre="Duplicate")
        with pytest.raises(ValueError, match="Ya existe"):
            await service.crear(dupe)


# ══════════════════════════════════════════════════════════════════════════════
# 13. Materia Schemas
# ══════════════════════════════════════════════════════════════════════════════


class TestMateriaSchemas:
    """Suite: Materia Pydantic schemas — validation and serialization."""

    def test_materia_create_rejects_extra_fields(self):
        """WHEN MateriaCreate receives extra fields
        THEN validation error is raised."""
        from pydantic import ValidationError
        from app.schemas.estructura_academica import MateriaCreate

        with pytest.raises(ValidationError):
            MateriaCreate(codigo="PROG_I", nombre="Test", extra_field="nope")

    def test_materia_response_from_attributes(self):
        """WHEN MateriaResponse is created from ORM attributes
        THEN it serializes correctly."""
        from app.schemas.estructura_academica import MateriaResponse
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        response = MateriaResponse(
            id=uuid.uuid4(),
            codigo="PROG_I",
            nombre="Programacion I",
            estado="ACTIVA",
            grupo_plus=None,
            created_at=now,
            updated_at=now,
        )
        assert response.codigo == "PROG_I"
        assert response.estado == "ACTIVA"


# ══════════════════════════════════════════════════════════════════════════════
# 14.x — Router Integration Tests
# ══════════════════════════════════════════════════════════════════════════════

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.dependencies import get_current_user, get_db
from app.core.tenancy import set_tenant
from app.models.tenant import Tenant
from app.schemas.auth import CurrentUser


@pytest.fixture
def test_app():
    """Create a fresh app with the estructura_academica router wired."""
    from app.main import create_app
    from app.api.v1.routers.estructura_academica import router as ea_router

    app = create_app()
    app.include_router(ea_router, prefix="/api/v1")
    return app


@pytest.fixture
async def seeded_tenant(test_session, request) -> Tenant:
    """Seed a tenant unique to each test function."""
    slug = f"rt-{request.node.name[:45]}"
    tenant = Tenant(name="Router Test", slug=slug)
    test_session.add(tenant)
    await test_session.flush()
    return tenant


def _make_admin_user(tenant_id: uuid.UUID) -> CurrentUser:
    """Create a CurrentUser with ADMIN role for testing."""
    return CurrentUser(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        roles=["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


# ══════════════════════════════════════════════════════════════════════════════
# Carrera endpoints
# ══════════════════════════════════════════════════════════════════════════════


class TestCarreraEndpoints:
    """Integration tests for /api/v1/admin/carreras endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_carrera_returns_201(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN valid CarreraCreate data
        WHEN POST /api/v1/admin/carreras
        THEN 201 with carrera data."""
        user = _make_admin_user(seeded_tenant.id)

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/carreras",
                    json={"codigo": "ING", "nombre": "Ingenieria"},
                )

        assert response.status_code == 201
        data = response.json()
        assert data["codigo"] == "ING"
        assert data["nombre"] == "Ingenieria"
        assert data["estado"] == "ACTIVA"
        assert "id" in data
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_carrera_duplicate_returns_409(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN an existing carrera with the same codigo
        WHEN POST /api/v1/admin/carreras
        THEN 409 conflict."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING",
            nombre="Ingenieria",
            tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/carreras",
                    json={"codigo": "ING", "nombre": "Ingenieria Dupe"},
                )

        assert response.status_code == 409
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_carreras_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN seeded carreras
        WHEN GET /api/v1/admin/carreras
        THEN 200 with list."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        test_session.add_all([
            Carrera(codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id),
            Carrera(codigo="LIC", nombre="Licenciatura", tenant_id=seeded_tenant.id),
        ])
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/admin/carreras")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_carrera_by_id_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded carrera
        WHEN GET /api/v1/admin/carreras/{id}
        THEN 200 with carrera data."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(f"/api/v1/admin/carreras/{carrera.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["codigo"] == "ING"
        assert data["nombre"] == "Ingenieria"
        assert data["id"] == str(carrera.id)
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_carrera_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded carrera
        WHEN PATCH /api/v1/admin/carreras/{id}
        THEN 200 with updated data."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.patch(
                    f"/api/v1/admin/carreras/{carrera.id}",
                    json={"nombre": "Ingenieria Actualizada"},
                )

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "Ingenieria Actualizada"
        assert data["codigo"] == "ING"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_carrera_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded carrera without active cohorts
        WHEN DELETE /api/v1/admin/carreras/{id}
        THEN 200 with estado=INACTIVA."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.delete(f"/api/v1/admin/carreras/{carrera.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "INACTIVA"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_carrera_with_active_cohortes_returns_409(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a carrera with an active cohorte
        WHEN DELETE /api/v1/admin/carreras/{id}
        THEN 409 conflict."""
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()
        cohorte = Cohorte(
            nombre="2024",
            carrera_id=carrera.id,
            tenant_id=seeded_tenant.id,
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        test_session.add(cohorte)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.delete(f"/api/v1/admin/carreras/{carrera.id}")

        assert response.status_code == 409
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_endpoint_returns_401_without_auth(self, test_app):
        """GIVEN no authentication
        WHEN GET /api/v1/admin/carreras
        THEN 401 is returned."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/carreras")

        assert response.status_code == 401

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_carrera_endpoint_returns_403_without_permission(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN authenticated user WITHOUT estructura:gestionar
        WHEN GET /api/v1/admin/carreras
        THEN 403 is returned."""
        user = _make_admin_user(seeded_tenant.id)

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estado:ver"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/admin/carreras")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Cohorte endpoints
# ══════════════════════════════════════════════════════════════════════════════


class TestCohorteEndpoints:
    """Integration tests for /api/v1/admin/cohortes endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_cohorte_returns_201(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN valid CohorteCreate data
        WHEN POST /api/v1/admin/cohortes
        THEN 201 with cohorte data."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/cohortes",
                    json={
                        "nombre": "2024",
                        "carrera_id": str(carrera.id),
                        "anio": 2024,
                        "vig_desde": "2024-03-01",
                    },
                )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "2024"
        assert data["carrera_id"] == str(carrera.id)
        assert data["estado"] == "ACTIVA"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_cohorte_con_carrera_inactiva_returns_409(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a carrera with estado=INACTIVA
        WHEN POST /api/v1/admin/cohortes
        THEN 409 conflict."""
        from app.models.carrera import Carrera

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING",
            nombre="Ingenieria",
            tenant_id=seeded_tenant.id,
            estado="INACTIVA",
        )
        test_session.add(carrera)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/cohortes",
                    json={
                        "nombre": "2024",
                        "carrera_id": str(carrera.id),
                        "anio": 2024,
                        "vig_desde": "2024-03-01",
                    },
                )

        assert response.status_code == 409
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_cohortes_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN seeded cohortes
        WHEN GET /api/v1/admin/cohortes
        THEN 200 with list."""
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()
        test_session.add_all([
            Cohorte(
                nombre="2024", carrera_id=carrera.id, tenant_id=seeded_tenant.id,
                anio=2024, vig_desde=date(2024, 3, 1),
            ),
            Cohorte(
                nombre="2025", carrera_id=carrera.id, tenant_id=seeded_tenant.id,
                anio=2025, vig_desde=date(2025, 3, 1),
            ),
        ])
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/admin/cohortes")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_cohortes_filter_by_carrera(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN cohortes for two carreras
        WHEN GET /api/v1/admin/cohortes?carrera_id=X
        THEN only matching cohortes returned."""
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        user = _make_admin_user(seeded_tenant.id)
        carrera_a = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        carrera_b = Carrera(
            codigo="LIC", nombre="Licenciatura", tenant_id=seeded_tenant.id,
        )
        test_session.add_all([carrera_a, carrera_b])
        await test_session.flush()
        cohorte_a = Cohorte(
            nombre="2024", carrera_id=carrera_a.id, tenant_id=seeded_tenant.id,
            anio=2024, vig_desde=date(2024, 3, 1),
        )
        cohorte_b = Cohorte(
            nombre="2024", carrera_id=carrera_b.id, tenant_id=seeded_tenant.id,
            anio=2024, vig_desde=date(2024, 3, 1),
        )
        test_session.add_all([cohorte_a, cohorte_b])
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(
                    f"/api/v1/admin/cohortes?carrera_id={carrera_a.id}",
                )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["carrera_id"] == str(carrera_a.id)
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_cohorte_by_id_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded cohorte
        WHEN GET /api/v1/admin/cohortes/{id}
        THEN 200 with cohorte data."""
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()
        cohorte = Cohorte(
            nombre="2024", carrera_id=carrera.id, tenant_id=seeded_tenant.id,
            anio=2024, vig_desde=date(2024, 3, 1),
        )
        test_session.add(cohorte)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(f"/api/v1/admin/cohortes/{cohorte.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "2024"
        assert data["id"] == str(cohorte.id)
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_cohorte_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded cohorte
        WHEN DELETE /api/v1/admin/cohortes/{id}
        THEN 200 with estado=INACTIVA."""
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        user = _make_admin_user(seeded_tenant.id)
        carrera = Carrera(
            codigo="ING", nombre="Ingenieria", tenant_id=seeded_tenant.id,
        )
        test_session.add(carrera)
        await test_session.flush()
        cohorte = Cohorte(
            nombre="2024", carrera_id=carrera.id, tenant_id=seeded_tenant.id,
            anio=2024, vig_desde=date(2024, 3, 1),
        )
        test_session.add(cohorte)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.delete(f"/api/v1/admin/cohortes/{cohorte.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "INACTIVA"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cohorte_endpoint_returns_401_without_auth(self, test_app):
        """GIVEN no authentication
        WHEN GET /api/v1/admin/cohortes
        THEN 401."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/cohortes")

        assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════════════════
# Materia endpoints
# ══════════════════════════════════════════════════════════════════════════════


class TestMateriaEndpoints:
    """Integration tests for /api/v1/admin/materias endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_materia_returns_201(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN valid MateriaCreate data
        WHEN POST /api/v1/admin/materias
        THEN 201 with materia data."""
        user = _make_admin_user(seeded_tenant.id)

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/materias",
                    json={"codigo": "MAT01", "nombre": "Matematicas"},
                )

        assert response.status_code == 201
        data = response.json()
        assert data["codigo"] == "MAT01"
        assert data["nombre"] == "Matematicas"
        assert data["estado"] == "ACTIVA"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_materia_duplicate_returns_409(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN an existing materia with the same codigo
        WHEN POST /api/v1/admin/materias
        THEN 409 conflict."""
        from app.models.materia import Materia

        user = _make_admin_user(seeded_tenant.id)
        materia = Materia(
            codigo="MAT01",
            nombre="Matematicas",
            tenant_id=seeded_tenant.id,
        )
        test_session.add(materia)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/admin/materias",
                    json={"codigo": "MAT01", "nombre": "Matematicas Dupe"},
                )

        assert response.status_code == 409
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_list_materias_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN seeded materias
        WHEN GET /api/v1/admin/materias
        THEN 200 with list."""
        from app.models.materia import Materia

        user = _make_admin_user(seeded_tenant.id)
        test_session.add_all([
            Materia(codigo="MAT01", nombre="Matematicas", tenant_id=seeded_tenant.id),
            Materia(codigo="FIS01", nombre="Fisica", tenant_id=seeded_tenant.id),
        ])
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/admin/materias")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_materia_by_id_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded materia
        WHEN GET /api/v1/admin/materias/{id}
        THEN 200 with materia data."""
        from app.models.materia import Materia

        user = _make_admin_user(seeded_tenant.id)
        materia = Materia(
            codigo="MAT01", nombre="Matematicas", tenant_id=seeded_tenant.id,
        )
        test_session.add(materia)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(f"/api/v1/admin/materias/{materia.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["codigo"] == "MAT01"
        assert data["id"] == str(materia.id)
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_materia_returns_200(
        self, test_app, test_session, seeded_tenant,
    ):
        """GIVEN a seeded materia
        WHEN DELETE /api/v1/admin/materias/{id}
        THEN 200 with estado=INACTIVA."""
        from app.models.materia import Materia

        user = _make_admin_user(seeded_tenant.id)
        materia = Materia(
            codigo="MAT01", nombre="Matematicas", tenant_id=seeded_tenant.id,
        )
        test_session.add(materia)
        await test_session.flush()

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session
        set_tenant(seeded_tenant.id)

        with patch(
            "app.core.dependencies.resolve_effective_permissions",
            new_callable=AsyncMock,
        ) as mock_resolve:
            mock_resolve.return_value = {"estructura:gestionar"}
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.delete(f"/api/v1/admin/materias/{materia.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "INACTIVA"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_materia_endpoint_returns_401_without_auth(self, test_app):
        """GIVEN no authentication
        WHEN GET /api/v1/admin/materias
        THEN 401."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/materias")

        assert response.status_code == 401
