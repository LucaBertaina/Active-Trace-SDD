"""Tests for C-17 Programas y Fechas Académicas — ProgramaMateria.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Models tested: ProgramaMateria.
All DB tests use a real PostgreSQL instance via the ``test_session`` fixture.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

# Import models so Base.metadata registers their tables for DDL setup
from app.models.tenant import Tenant
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.materia import Materia
from app.models.enums import EstadoEntidad
from app.models.programa_materia import ProgramaMateria
from app.models.user import User
from app.repositories.programa_materia_repository import ProgramaMateriaRepository
from app.schemas.programa_materia import ProgramaMateriaCreate, ProgramaMateriaResponse
from app.services.programa_materia_service import ProgramaMateriaService
from app.services.audit_service import audit, AUDIT_PROGRAMA_MATERIA_CREAR


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_tenant(session: AsyncSession, slug: str = "test-uni") -> Tenant:
    """Create and flush a test tenant."""
    tenant = Tenant(name="Test University", slug=slug)
    session.add(tenant)
    await session.flush()
    return tenant


async def _seed_carrera(session: AsyncSession, tenant_id: uuid.UUID) -> Carrera:
    """Create and flush a test carrera."""
    carrera = Carrera(
        tenant_id=tenant_id,
        codigo="TUPAD",
        nombre="Tecnicatura Universitaria en Programación",
    )
    session.add(carrera)
    await session.flush()
    return carrera


async def _seed_cohorte(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    carrera_id: uuid.UUID,
) -> Cohorte:
    """Create and flush a test cohorte."""
    cohorte = Cohorte(
        tenant_id=tenant_id,
        carrera_id=carrera_id,
        nombre="2026",
        anio=2026,
        vig_desde=date(2026, 1, 1),
    )
    session.add(cohorte)
    await session.flush()
    return cohorte


async def _seed_materia(session: AsyncSession, tenant_id: uuid.UUID) -> Materia:
    """Create and flush a test materia (tenant-wide catalogue, no carrera FK)."""
    materia = Materia(
        tenant_id=tenant_id,
        codigo="PG1",
        nombre="Programación I",
    )
    session.add(materia)
    await session.flush()
    return materia


async def _seed_user(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    *,
    email: str = "test@activia-trace.com",
    nombre: str = "Test",
    apellidos: str = "User",
) -> User:
    """Create and flush a test user."""
    user = User(
        tenant_id=tenant_id,
        email=email,
        email_hash=email.replace("@", "_"),
        password_hash="hash",
        nombre=nombre,
        apellidos=apellidos,
    )
    session.add(user)
    await session.flush()
    return user


async def _seed_defaults(
    session: AsyncSession,
) -> tuple[Tenant, Carrera, Cohorte, Materia]:
    """Create default test entities and return them."""
    tenant = await _seed_tenant(session)
    carrera = await _seed_carrera(session, tenant.id)
    cohorte = await _seed_cohorte(session, tenant.id, carrera.id)
    materia = await _seed_materia(session, tenant.id)
    return tenant, carrera, cohorte, materia


# ══════════════════════════════════════════════════════════════════════════════
# 1. Model Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestProgramaMateriaModel:
    """Suite: ProgramaMateria ORM model."""

    def test_programa_materia_has_required_fields(self):
        """GIVEN the ProgramaMateria model
        WHEN its columns are inspected
        THEN it has id, tenant_id, materia_id, carrera_id, cohorte_id,
        titulo, referencia_archivo, cargado_at, and timestamps."""
        mapper = inspect(ProgramaMateria)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "materia_id" in col_names
        assert "carrera_id" in col_names
        assert "cohorte_id" in col_names
        assert "titulo" in col_names
        assert "referencia_archivo" in col_names
        assert "cargado_at" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_programa_materia_creation(self, test_session: AsyncSession):
        """WHEN a ProgramaMateria is created with minimal attrs
        THEN id is auto-generated UUID, titulo matches, cargado_at defaults."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)

        programa = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa de Programación I 2026",
        )
        assert isinstance(programa.id, uuid.UUID)
        test_session.add(programa)
        await test_session.flush()
        await test_session.refresh(programa)

        assert programa.titulo == "Programa de Programación I 2026"
        assert programa.referencia_archivo is None
        assert programa.cargado_at is not None
        assert isinstance(programa.cargado_at, datetime)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_programa_materia_with_referencia(self, test_session: AsyncSession):
        """WHEN a ProgramaMateria is created with referencia_archivo
        THEN the field is stored correctly."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)

        programa = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa con archivo",
            referencia_archivo="https://storage.example.com/programa.pdf",
        )
        test_session.add(programa)
        await test_session.flush()
        await test_session.refresh(programa)

        assert programa.referencia_archivo == "https://storage.example.com/programa.pdf"
        assert programa.titulo == "Programa con archivo"


# ══════════════════════════════════════════════════════════════════════════════
# 2. Repository Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestProgramaMateriaRepository:
    """Suite: ProgramaMateriaRepository with tenant isolation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_get(self, test_session: AsyncSession):
        """WHEN a ProgramaMateria is created via repo
        THEN it is retrievable by get()."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        repo = ProgramaMateriaRepository(test_session, tenant_id=tenant.id)

        programa = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa Test",
        )
        created = await repo.create(programa)

        retrieved = await repo.get(created.id)
        assert retrieved is not None
        assert retrieved.titulo == "Programa Test"
        assert retrieved.id == created.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_filtered(self, test_session: AsyncSession):
        """WHEN get_many_filtered is called with filters
        THEN only matching records are returned, ordered by cargado_at desc."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        repo = ProgramaMateriaRepository(test_session, tenant_id=tenant.id)

        # Create two programs
        p1 = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa A",
        )
        p2 = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa B",
        )
        await repo.create(p1)
        await repo.create(p2)

        # Filter by materia_id
        results = await repo.get_many_filtered(materia_id=materia.id)
        assert len(results) == 2
        # Ordered by cargado_at desc
        assert results[0].cargado_at >= results[1].cargado_at
        assert {r.titulo for r in results} == {"Programa A", "Programa B"}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete(self, test_session: AsyncSession):
        """WHEN soft_delete is called
        THEN deleted_at is set and get() excludes it by default."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        repo = ProgramaMateriaRepository(test_session, tenant_id=tenant.id)

        programa = ProgramaMateria(
            tenant_id=tenant.id,
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa to delete",
        )
        created = await repo.create(programa)

        await repo.soft_delete(created.id)

        # Default get (without include_deleted) returns None
        retrieved = await repo.get(created.id)
        assert retrieved is None

        # With include_deleted=True it should be found
        retrieved_with_deleted = await repo.get(created.id, include_deleted=True)
        assert retrieved_with_deleted is not None
        assert retrieved_with_deleted.deleted_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_isolation(self, test_session: AsyncSession):
        """WHEN two tenants have records
        THEN tenant A cannot see tenant B's records."""
        tenant1 = await _seed_tenant(session=test_session, slug="tenant-a")
        tenant2 = await _seed_tenant(session=test_session, slug="tenant-b")

        repo1 = ProgramaMateriaRepository(test_session, tenant_id=tenant1.id)
        repo2 = ProgramaMateriaRepository(test_session, tenant_id=tenant2.id)

        # Create carreras, cohortes, materias for each tenant
        carrera1 = await _seed_carrera(test_session, tenant1.id)
        carrera2 = await _seed_carrera(test_session, tenant2.id)

        cohorte1 = await _seed_cohorte(test_session, tenant1.id, carrera1.id)
        cohorte2 = await _seed_cohorte(test_session, tenant2.id, carrera2.id)

        materia1 = await _seed_materia(test_session, tenant1.id)
        materia2 = await _seed_materia(test_session, tenant2.id)

        p1 = ProgramaMateria(
            tenant_id=tenant1.id,
            materia_id=materia1.id,
            carrera_id=carrera1.id,
            cohorte_id=cohorte1.id,
            titulo="T1 Program",
        )
        p2 = ProgramaMateria(
            tenant_id=tenant2.id,
            materia_id=materia2.id,
            carrera_id=carrera2.id,
            cohorte_id=cohorte2.id,
            titulo="T2 Program",
        )
        await repo1.create(p1)
        await repo2.create(p2)

        # repo1 should only see tenant1's record
        results1 = await repo1.get_many_filtered()
        assert len(results1) == 1
        assert results1[0].titulo == "T1 Program"

        # repo2 should only see tenant2's record
        results2 = await repo2.get_many_filtered()
        assert len(results2) == 1
        assert results2[0].titulo == "T2 Program"


# ══════════════════════════════════════════════════════════════════════════════
# 3. Schema Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestProgramaMateriaSchemas:
    """Suite: Pydantic schemas for ProgramaMateria."""

    def test_create_schema_forbids_extra(self):
        """GIVEN ProgramaMateriaCreate
        WHEN constructed with extra fields
        THEN it raises validation error."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ProgramaMateriaCreate(
                materia_id=uuid.uuid4(),
                carrera_id=uuid.uuid4(),
                cohorte_id=uuid.uuid4(),
                titulo="Test",
                extra_field="not allowed",
            )

    def test_create_schema_minimal(self):
        """GIVEN ProgramaMateriaCreate with minimal fields
        WHEN constructed
        THEN it succeeds and referencia_archivo defaults to None."""
        data = ProgramaMateriaCreate(
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            titulo="Programa de Prueba",
        )
        assert data.titulo == "Programa de Prueba"
        assert data.referencia_archivo is None

    def test_create_schema_with_referencia(self):
        """GIVEN ProgramaMateriaCreate with referencia_archivo
        WHEN constructed
        THEN the field is stored."""
        data = ProgramaMateriaCreate(
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            titulo="Programa con archivo",
            referencia_archivo="s3://bucket/programa.pdf",
        )
        assert data.referencia_archivo == "s3://bucket/programa.pdf"

    def test_response_schema_from_attributes(self):
        """GIVEN ProgramaMateriaResponse
        WHEN constructed from ORM attributes
        THEN it includes all required fields."""
        now = datetime.now()
        data = ProgramaMateriaResponse(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            titulo="Programa Response",
            cargado_at=now,
            created_at=now,
            deleted_at=None,
        )
        assert data.titulo == "Programa Response"
        assert data.id is not None
        assert data.deleted_at is None

    def test_response_schema_referencia_nullable(self):
        """GIVEN ProgramaMateriaResponse with referencia_archivo=None
        WHEN constructed
        THEN it accepts None."""
        now = datetime.now()
        data = ProgramaMateriaResponse(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            titulo="Test",
            cargado_at=now,
            created_at=now,
            deleted_at=None,
            referencia_archivo=None,
        )
        assert data.referencia_archivo is None


# ══════════════════════════════════════════════════════════════════════════════
# 4. Service Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestProgramaMateriaService:
    """Suite: ProgramaMateriaService business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_with_audit(self, test_session: AsyncSession):
        """WHEN crear is called
        THEN entity is created and audit log is written."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        user = await _seed_user(test_session, tenant.id)

        actor_id = user.id
        service = ProgramaMateriaService(test_session, tenant_id=tenant.id)

        data = ProgramaMateriaCreate(
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa con auditoría",
        )
        entity = await service.crear(data, actor_id=actor_id)

        assert entity.id is not None
        assert entity.titulo == "Programa con auditoría"
        assert entity.cargado_at is not None

        # Verify audit log was created
        from app.models.audit_log import AuditLog

        audit_query = select(AuditLog).where(
            AuditLog.accion == AUDIT_PROGRAMA_MATERIA_CREAR
        )
        result = await test_session.execute(audit_query)
        audit_entries = list(result.scalars().all())
        assert len(audit_entries) >= 1
        assert audit_entries[0].actor_id == actor_id
        assert audit_entries[0].materia_id == materia.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_con_filtros(self, test_session: AsyncSession):
        """WHEN listar is called with filters
        THEN only matching records are returned."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        user = await _seed_user(test_session, tenant.id)
        service = ProgramaMateriaService(test_session, tenant_id=tenant.id)

        # Create two records (via service)
        data1 = ProgramaMateriaCreate(
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa Alpha",
        )
        data2 = ProgramaMateriaCreate(
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa Beta",
        )
        await service.crear(data1, actor_id=user.id)
        await service.crear(data2, actor_id=user.id)

        # List without filters — both
        all_results = await service.listar()
        assert len(all_results) >= 2

        # List with materia_id filter
        filtered = await service.listar(materia_id=materia.id)
        assert len(filtered) >= 2
        # Ordered by cargado_at desc
        assert filtered[0].cargado_at >= filtered[1].cargado_at
        titulos = {r.titulo for r in filtered}
        assert titulos == {"Programa Alpha", "Programa Beta"}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_returns_404(self, test_session: AsyncSession):
        """WHEN obtener is called with non-existent ID
        THEN HTTPException 404 is raised."""
        tenant, _carrera, _cohorte, _materia = await _seed_defaults(test_session)
        service = ProgramaMateriaService(test_session, tenant_id=tenant.id)

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as excinfo:
            await service.obtener(uuid.uuid4())
        assert excinfo.value.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_eliminar_soft_delete(self, test_session: AsyncSession):
        """WHEN eliminar is called
        THEN entity is soft-deleted."""
        tenant, carrera, cohorte, materia = await _seed_defaults(test_session)
        user = await _seed_user(test_session, tenant.id)
        service = ProgramaMateriaService(test_session, tenant_id=tenant.id)

        data = ProgramaMateriaCreate(
            materia_id=materia.id,
            carrera_id=carrera.id,
            cohorte_id=cohorte.id,
            titulo="Programa to soft-delete",
        )
        entity = await service.crear(data, actor_id=user.id)

        await service.eliminar(entity.id)

        # Verify it's gone on default get
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as excinfo:
            await service.obtener(entity.id)
        assert excinfo.value.status_code == 404

        # Verify it exists with include_deleted
        repo = ProgramaMateriaRepository(test_session, tenant_id=tenant.id)
        deleted = await repo.get(entity.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_eliminar_inexistente_returns_404(self, test_session: AsyncSession):
        """WHEN eliminar is called with non-existent ID
        THEN HTTPException 404 is raised."""
        tenant, _carrera, _cohorte, _materia = await _seed_defaults(test_session)
        service = ProgramaMateriaService(test_session, tenant_id=tenant.id)

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as excinfo:
            await service.eliminar(uuid.uuid4())
        assert excinfo.value.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# 5. Router Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestProgramaMateriaRouter:
    """Suite: Integration tests via HTTPX async client."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_post_programas_returns_403_without_permission(self, async_client):
        """GIVEN a client without estructura:gestionar
        WHEN POST /api/v1/programas
        THEN it returns 403."""
        response = await async_client.post(
            "/api/v1/programas",
            json={
                "materia_id": str(uuid.uuid4()),
                "carrera_id": str(uuid.uuid4()),
                "cohorte_id": str(uuid.uuid4()),
                "titulo": "Test Program",
            },
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_programas_returns_200(self, async_client):
        """GIVEN a valid async client with auth override
        WHEN GET /api/v1/programas
        THEN it returns 200."""
        response = await async_client.get("/api/v1/programas")
        assert response.status_code == 200

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_programa_404(self, async_client):
        """GIVEN a non-existent programa ID
        WHEN GET /api/v1/programas/{id}
        THEN it returns 404."""
        response = await async_client.get(
            f"/api/v1/programas/{uuid.uuid4()}",
        )
        assert response.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_programas_returns_403_without_permission(self, async_client):
        """GIVEN a client without estructura:gestionar
        WHEN DELETE /api/v1/programas/{id}
        THEN it returns 403."""
        response = await async_client.delete(
            f"/api/v1/programas/{uuid.uuid4()}",
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_programa_404(self, async_client):
        """GIVEN a non-existent programa ID without permission
        WHEN DELETE /api/v1/programas/{id}
        THEN it returns 403 (permission check happens before 404)."""
        response = await async_client.delete(
            f"/api/v1/programas/{uuid.uuid4()}",
        )
        assert response.status_code == 403


# ══════════════════════════════════════════════════════════════════════════════
# 6. Audit Constant Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditConstant:
    """Suite: Verify AUDIT_PROGRAMA_MATERIA_CREAR constant."""

    def test_audit_constant_exists(self):
        """GIVEN the audit service module
        WHEN AUDIT_PROGRAMA_MATERIA_CREAR is imported
        THEN it equals 'PROGRAMA_MATERIA_CREAR'."""
        assert AUDIT_PROGRAMA_MATERIA_CREAR == "PROGRAMA_MATERIA_CREAR"
