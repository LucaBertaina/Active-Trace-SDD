"""Tests for C-08: Equipos Docentes — repository, service, router, export.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

import uuid
from datetime import date
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

# Import models so Base.metadata registers tables for DDL setup
from app.models.user import User  # noqa: F401, E402
from app.models.rol import Rol  # noqa: F401, E402
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402
from app.models.asignacion import Asignacion  # noqa: F401, E402


# ══════════════════════════════════════════════════════════════════════════════
# 1 — AsignacionRepository extensions tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAsignacionRepositoryGetEquipo:
    """Suite: AsignacionRepository.get_equipo()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_equipo_returns_team_assignments(self, test_session):
        """GIVEN 3 asignaciones sharing materia×carrera×cohorte
        WHEN get_equipo() is called with that tuple
        THEN all 3 assignments are returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        tenant = Tenant(name="GetEquipo", slug="get-equipo")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="ge@t.com", email_hash="ge_h",
                     password_hash="h", nombre="GE", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        # Create FK references so Asignacion insert doesn't fail
        materia = Materia(id=materia_id, tenant_id=tenant.id, codigo="MAT-GE", nombre="Materia GE")
        carrera = Carrera(id=carrera_id, tenant_id=tenant.id, codigo="CAR-GE", nombre="Carrera GE")
        cohorte = Cohorte(id=cohorte_id, tenant_id=tenant.id, carrera_id=carrera_id,
                          nombre="COH-GE", anio=2025, vig_desde=date(2025, 1, 1))
        test_session.add_all([materia, carrera, cohorte])
        await test_session.flush()

        asignaciones = [
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                       desde=date(2025, 1, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                       desde=date(2025, 2, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                       desde=date(2025, 3, 1)),
        ]
        test_session.add_all(asignaciones)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        results = await repo.get_equipo(materia_id, carrera_id, cohorte_id)

        assert len(results) == 3
        ids = {a.id for a in results}
        assert ids == {a.id for a in asignaciones}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_equipo_empty_when_no_match(self, test_session):
        """GIVEN no assignments with the given tuple
        WHEN get_equipo() is called
        THEN empty list is returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant

        tenant = Tenant(name="GetEqEmpty", slug="get-eq-empty")
        test_session.add(tenant)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        results = await repo.get_equipo(uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
        assert results == []

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_equipo_excludes_soft_deleted(self, test_session):
        """GIVEN 1 active + 1 soft-deleted asignacion in the same team
        WHEN get_equipo() is called
        THEN only the active one is returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte
        from datetime import datetime, timezone

        tenant = Tenant(name="GetEqSD", slug="get-eq-sd")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="gesd@t.com", email_hash="gesd_h",
                     password_hash="h", nombre="GESD", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        # Create FK references
        test_session.add_all([
            Materia(id=materia_id, tenant_id=tenant.id, codigo="MAT-GESD", nombre="Materia GESD"),
            Carrera(id=carrera_id, tenant_id=tenant.id, codigo="CAR-GESD", nombre="Carrera GESD"),
            Cohorte(id=cohorte_id, tenant_id=tenant.id, carrera_id=carrera_id,
                    nombre="COH-GESD", anio=2025, vig_desde=date(2025, 1, 1)),
        ])
        await test_session.flush()

        activa = Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                            materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                            desde=date(2025, 1, 1))
        borrada = Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                             materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                             desde=date(2025, 2, 1),
                             deleted_at=datetime(2025, 6, 1, tzinfo=timezone.utc))
        test_session.add_all([activa, borrada])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        results = await repo.get_equipo(materia_id, carrera_id, cohorte_id)

        assert len(results) == 1
        assert results[0].id == activa.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_equipo_tenant_isolation(self, test_session):
        """GIVEN two tenants with same materia×carrera×cohorte
        WHEN each tenant's repo calls get_equipo()
        THEN only its own assignments are returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        t1 = Tenant(name="T1-EQ", slug="t1-eq")
        t2 = Tenant(name="T2-EQ", slug="t2-eq")
        test_session.add_all([t1, t2])
        await test_session.flush()

        u1 = User(tenant_id=t1.id, email="u1eq@t.com", email_hash="u1eqh",
                   password_hash="h", nombre="U1", apellidos="EQ")
        u2 = User(tenant_id=t2.id, email="u2eq@t.com", email_hash="u2eqh",
                   password_hash="h", nombre="U2", apellidos="EQ")
        test_session.add_all([u1, u2])
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        # Create FK references (tenant isolation is at Asignacion level, not Materia level)
        test_session.add_all([
            Materia(id=materia_id, tenant_id=t1.id, codigo="MAT-TI", nombre="Mat TI"),
            Carrera(id=carrera_id, tenant_id=t1.id, codigo="CAR-TI", nombre="Car TI"),
            Cohorte(id=cohorte_id, tenant_id=t1.id, carrera_id=carrera_id,
                    nombre="COH-TI", anio=2025, vig_desde=date(2025, 1, 1)),
        ])
        await test_session.flush()

        a1 = Asignacion(tenant_id=t1.id, usuario_id=u1.id, rol_id=rol.id,
                        materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                        desde=date(2025, 1, 1))
        a2 = Asignacion(tenant_id=t2.id, usuario_id=u2.id, rol_id=rol.id,
                        materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                        desde=date(2025, 1, 1))
        test_session.add_all([a1, a2])
        await test_session.flush()

        repo1 = AsignacionRepository(test_session, tenant_id=t1.id)
        repo2 = AsignacionRepository(test_session, tenant_id=t2.id)

        t1_results = await repo1.get_equipo(materia_id, carrera_id, cohorte_id)
        t2_results = await repo2.get_equipo(materia_id, carrera_id, cohorte_id)

        assert len(t1_results) == 1
        assert len(t2_results) == 1
        assert t1_results[0].tenant_id == t1.id
        assert t2_results[0].tenant_id == t2.id


class TestAsignacionRepositoryBatchCreate:
    """Suite: AsignacionRepository.batch_create()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_batch_create_persists_all(self, test_session):
        """GIVEN a list of 3 Asignacion objects
        WHEN batch_create() is called
        THEN all 3 are persisted with IDs assigned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="BatchCreate", slug="batch-create")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="bc@t.com", email_hash="bc_h",
                     password_hash="h", nombre="BC", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)

        asignaciones = [
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       desde=date(2025, 1, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       desde=date(2025, 2, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       desde=date(2025, 3, 1)),
        ]

        created = await repo.batch_create(asignaciones)

        assert len(created) == 3
        for a in created:
            assert a.id is not None
            assert a.created_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_batch_create_rollback_on_fk_error(self, test_session):
        """GIVEN a batch with an invalid usuario_id
        WHEN batch_create() is called
        THEN a rollback occurs and no assignments are persisted."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from sqlalchemy.exc import IntegrityError

        tenant = Tenant(name="BatchFK", slug="batch-fk")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="bfk@t.com", email_hash="bfk_h",
                     password_hash="h", nombre="BFK", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)

        invalid_id = uuid.uuid4()
        asignaciones = [
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       desde=date(2025, 1, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=invalid_id, rol_id=rol.id,
                       desde=date(2025, 2, 1)),
        ]

        with pytest.raises(IntegrityError):
            await repo.batch_create(asignaciones)

        # Rollback required — session is in pending-rollback state after FK violation
        await test_session.rollback()

        # Verify no assignments were created (fresh query in new subtransaction)
        all_asigs = await repo.get_many()
        assert len(all_asigs) == 0


class TestAsignacionRepositoryUpdateVigencia:
    """Suite: AsignacionRepository.update_vigencia_equipo()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_vigencia_updates_all(self, test_session):
        """GIVEN 2 asignaciones in a team with old dates
        WHEN update_vigencia_equipo() is called with new desde/hasta
        THEN both are updated."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        tenant = Tenant(name="UpdVig", slug="upd-vig")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="uv@t.com", email_hash="uv_h",
                     password_hash="h", nombre="UV", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        # Create FK references
        test_session.add_all([
            Materia(id=materia_id, tenant_id=tenant.id, codigo="MAT-UV", nombre="Materia UV"),
            Carrera(id=carrera_id, tenant_id=tenant.id, codigo="CAR-UV", nombre="Carrera UV"),
            Cohorte(id=cohorte_id, tenant_id=tenant.id, carrera_id=carrera_id,
                    nombre="COH-UV", anio=2025, vig_desde=date(2025, 1, 1)),
        ])
        await test_session.flush()

        a1 = Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                        materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                        desde=date(2025, 1, 1), hasta=date(2025, 12, 31))
        a2 = Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                        materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                        desde=date(2025, 1, 1), hasta=date(2025, 12, 31))
        test_session.add_all([a1, a2])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        affected = await repo.update_vigencia_equipo(
            materia_id, carrera_id, cohorte_id,
            desde=date(2025, 3, 1), hasta=date(2025, 9, 30),
        )

        assert affected == 2

        # Verify updates
        updated = await repo.get_equipo(materia_id, carrera_id, cohorte_id)
        for a in updated:
            assert a.desde == date(2025, 3, 1)
            assert a.hasta == date(2025, 9, 30)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_vigencia_partial(self, test_session):
        """GIVEN assignments in a team
        WHEN update_vigencia_equipo() is called with only desde=None
        THEN only hasta is updated, desde preserved."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        tenant = Tenant(name="UpdVigPart", slug="upd-vig-part")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="uvp@t.com", email_hash="uvp_h",
                     password_hash="h", nombre="UVP", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        # Create FK references
        test_session.add_all([
            Materia(id=materia_id, tenant_id=tenant.id, codigo="MAT-UVP", nombre="Materia UVP"),
            Carrera(id=carrera_id, tenant_id=tenant.id, codigo="CAR-UVP", nombre="Carrera UVP"),
            Cohorte(id=cohorte_id, tenant_id=tenant.id, carrera_id=carrera_id,
                    nombre="COH-UVP", anio=2025, vig_desde=date(2025, 1, 1)),
        ])
        await test_session.flush()

        a = Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                       desde=date(2025, 1, 1), hasta=date(2025, 12, 31))
        test_session.add(a)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        await repo.update_vigencia_equipo(
            materia_id, carrera_id, cohorte_id,
            desde=None, hasta=date(2025, 10, 31),
        )

        updated = await repo.get_equipo(materia_id, carrera_id, cohorte_id)
        assert len(updated) == 1
        assert updated[0].desde == date(2025, 1, 1)  # preserved
        assert updated[0].hasta == date(2025, 10, 31)  # updated

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_vigencia_no_assignments_returns_zero(self, test_session):
        """GIVEN no assignments for the team tuple
        WHEN update_vigencia_equipo() is called
        THEN 0 is returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant

        tenant = Tenant(name="UpdVigZero", slug="upd-vig-zero")
        test_session.add(tenant)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        affected = await repo.update_vigencia_equipo(
            uuid.uuid4(), uuid.uuid4(), uuid.uuid4(),
            desde=date(2025, 1, 1),
        )
        assert affected == 0


class TestAsignacionRepositoryValidateUsers:
    """Suite: AsignacionRepository.validate_usuarios_en_tenant()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_validate_returns_existing_ids(self, test_session):
        """GIVEN 2 users in tenant and 1 non-existent UUID
        WHEN validate_usuarios_en_tenant() is called with all 3
        THEN only the 2 existing IDs are returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="ValUsers", slug="val-users")
        test_session.add(tenant)
        await test_session.flush()

        u1 = User(tenant_id=tenant.id, email="vu1@t.com", email_hash="vu1h",
                   password_hash="h", nombre="VU1", apellidos="T")
        u2 = User(tenant_id=tenant.id, email="vu2@t.com", email_hash="vu2h",
                   password_hash="h", nombre="VU2", apellidos="T")
        test_session.add_all([u1, u2])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        fake_id = uuid.uuid4()
        result = await repo.validate_usuarios_en_tenant([u1.id, u2.id, fake_id])

        assert result == {u1.id, u2.id}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_validate_tenant_isolation(self, test_session):
        """GIVEN users in two different tenants
        WHEN validate is called with a user from tenant B
        THEN that user is NOT returned for tenant A."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User

        t1 = Tenant(name="ValT1", slug="val-t1")
        t2 = Tenant(name="ValT2", slug="val-t2")
        test_session.add_all([t1, t2])
        await test_session.flush()

        u1 = User(tenant_id=t1.id, email="vt1@t.com", email_hash="vt1h",
                   password_hash="h", nombre="VT1", apellidos="T")
        u2 = User(tenant_id=t2.id, email="vt2@t.com", email_hash="vt2h",
                   password_hash="h", nombre="VT2", apellidos="T")
        test_session.add_all([u1, u2])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=t1.id)
        result = await repo.validate_usuarios_en_tenant([u1.id, u2.id])

        assert result == {u1.id}
        assert u2.id not in result


class TestAsignacionRepositoryCountEquipo:
    """Suite: AsignacionRepository.count_equipo()."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_count_equipo_returns_correct_count(self, test_session):
        """GIVEN 2 assignments in a team and 1 in another
        WHEN count_equipo() is called for the first team
        THEN it returns 2."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte

        tenant = Tenant(name="CountEq", slug="count-eq")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="ce@t.com", email_hash="ce_h",
                     password_hash="h", nombre="CE", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        mid = uuid.uuid4()
        cid = uuid.uuid4()
        coid = uuid.uuid4()

        # Create FK references
        test_session.add_all([
            Materia(id=mid, tenant_id=tenant.id, codigo="MAT-CE", nombre="Materia CE"),
            Carrera(id=cid, tenant_id=tenant.id, codigo="CAR-CE", nombre="Carrera CE"),
            Cohorte(id=coid, tenant_id=tenant.id, carrera_id=cid,
                    nombre="COH-CE", anio=2025, vig_desde=date(2025, 1, 1)),
        ])
        await test_session.flush()

        test_session.add_all([
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=mid, carrera_id=cid, cohorte_id=coid,
                       desde=date(2025, 1, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       materia_id=mid, carrera_id=cid, cohorte_id=coid,
                       desde=date(2025, 2, 1)),
            Asignacion(tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
                       desde=date(2025, 3, 1)),  # different team (FKs are None)
        ])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        count = await repo.count_equipo(mid, cid, coid)

        assert count == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_count_equipo_no_match_returns_zero(self, test_session):
        """GIVEN no assignments
        WHEN count_equipo() is called
        THEN it returns 0."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant

        tenant = Tenant(name="CountEqZero", slug="count-eq-zero")
        test_session.add(tenant)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        count = await repo.count_equipo(uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
        assert count == 0


# ══════════════════════════════════════════════════════════════════════════════
# 2 — EquipoService tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEquipoServiceMisEquipos:
    """Suite: EquipoService.mis_equipos()."""

    @pytest.fixture
    def service(self):
        return None  # Will be constructed in each test with mocks

    @pytest.mark.asyncio
    async def test_mis_equipos_filters_by_usuario(self):
        """GIVEN a mocked AsignacionService.listar
        WHEN mis_equipos() is called for a user
        THEN it passes the user_id to the service."""
        from app.services.equipo_service import EquipoService

        mock_asig_service = AsyncMock()
        mock_asig_service.listar.return_value = []

        service = EquipoService.__new__(EquipoService)
        service._asignacion_service = mock_asig_service
        service._repo = AsyncMock()

        uid = uuid.uuid4()
        result = await service.mis_equipos(uid)

        mock_asig_service.listar.assert_called_once()
        assert mock_asig_service.listar.call_args.kwargs["usuario_id"] == uid
        assert result == []

    @pytest.mark.asyncio
    async def test_mis_equipos_passes_filters(self):
        """GIVEN filters passed to mis_equipos
        WHEN called
        THEN filters are forwarded to listar()."""
        from app.services.equipo_service import EquipoService

        mock_asig_service = AsyncMock()
        mock_asig_service.listar.return_value = []

        service = EquipoService.__new__(EquipoService)
        service._asignacion_service = mock_asig_service
        service._repo = AsyncMock()

        uid = uuid.uuid4()
        materia_id = uuid.uuid4()
        result = await service.mis_equipos(uid, vigente=True, materia_id=materia_id)

        kwargs = mock_asig_service.listar.call_args.kwargs
        assert kwargs["usuario_id"] == uid
        assert kwargs["vigente"] is True
        assert kwargs["materia_id"] == materia_id


class TestEquipoServiceAsignacionMasiva:
    """Suite: EquipoService.asignacion_masiva()."""

    @pytest.mark.asyncio
    async def test_asignacion_masiva_creates_assignments(self):
        """GIVEN valid user_ids
        WHEN asignacion_masiva() is called
        THEN batch_create is called with the correct number of assignments."""
        from app.services.equipo_service import EquipoService
        from app.models.rol import Rol

        uid1 = uuid.uuid4()
        uid2 = uuid.uuid4()

        repo = AsyncMock()
        repo.validate_usuarios_en_tenant.return_value = {uid1, uid2}
        repo.batch_create.return_value = []

        mock_asig_service = AsyncMock()
        mock_asig_service._set_vigencia = MagicMock()  # sync method, not async

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._tenant_id = uuid.uuid4()

        await service.asignacion_masiva(
            usuario_ids=[uid1, uid2],
            rol_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            desde=date(2025, 1, 1),
            hasta=date(2025, 12, 31),
        )

        repo.validate_usuarios_en_tenant.assert_called_once_with([uid1, uid2])
        repo.batch_create.assert_called_once()
        created_list = repo.batch_create.call_args[0][0]
        assert len(created_list) == 2
        assert created_list[0].usuario_id == uid1
        assert created_list[1].usuario_id == uid2

    @pytest.mark.asyncio
    async def test_asignacion_masiva_rejects_invalid_users(self):
        """GIVEN some user_ids that don't exist in the tenant
        WHEN asignacion_masiva() is called
        THEN ValueError is raised."""
        from app.services.equipo_service import EquipoService

        valid_id = uuid.uuid4()

        repo = AsyncMock()
        repo.validate_usuarios_en_tenant.return_value = {valid_id}

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = AsyncMock()
        service._tenant_id = uuid.uuid4()

        invalid_id = uuid.uuid4()
        with pytest.raises(ValueError, match="Usuarios no encontrados"):
            await service.asignacion_masiva(
                usuario_ids=[valid_id, invalid_id],
                rol_id=uuid.uuid4(),
                materia_id=uuid.uuid4(),
                carrera_id=uuid.uuid4(),
                cohorte_id=uuid.uuid4(),
                desde=date(2025, 1, 1),
            )


class TestEquipoServiceClonar:
    """Suite: EquipoService.clonar_equipo()."""

    @pytest.mark.asyncio
    async def test_clonar_success(self):
        """GIVEN an origin team with vigentes assignments and empty destination
        WHEN clonar_equipo() is called
        THEN assignments are cloned with new dates."""
        from app.services.equipo_service import EquipoService
        from app.models.asignacion import Asignacion

        repo = AsyncMock()
        vigente_asig = Asignacion(
            usuario_id=uuid.uuid4(), rol_id=uuid.uuid4(),
            materia_id=uuid.uuid4(), carrera_id=uuid.uuid4(), cohorte_id=uuid.uuid4(),
            desde=date(2000, 1, 1), hasta=date(2050, 12, 31),
            comisiones=["A", "B"],
        )
        vigente_asig.tenant_id = uuid.uuid4()
        repo.get_equipo.return_value = [vigente_asig]
        repo.count_equipo.return_value = 0
        repo.batch_create.return_value = [vigente_asig]  # Mock return

        # _calcular_vigencia is sync — use MagicMock so it returns str, not coroutine
        mock_asig_service = MagicMock()
        mock_asig_service._calcular_vigencia.return_value = "VIGENTE"
        mock_asig_service._set_vigencia = MagicMock()

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._tenant_id = uuid.uuid4()

        result = await service.clonar_equipo(
            origen_materia_id=uuid.uuid4(), origen_carrera_id=uuid.uuid4(),
            origen_cohorte_id=uuid.uuid4(),
            destino_materia_id=uuid.uuid4(), destino_carrera_id=uuid.uuid4(),
            destino_cohorte_id=uuid.uuid4(),
            nuevo_desde=date(2026, 1, 1), nuevo_hasta=date(2026, 7, 31),
        )

        assert len(result) == 1
        repo.count_equipo.assert_called_once()
        repo.batch_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_clonar_origin_no_vigentes_raises(self):
        """GIVEN an origin team with no vigentes assignments
        WHEN clonar_equipo() is called
        THEN ValueError is raised."""
        from app.services.equipo_service import EquipoService
        from app.models.asignacion import Asignacion

        repo = AsyncMock()
        expired = Asignacion(
            usuario_id=uuid.uuid4(), rol_id=uuid.uuid4(),
            desde=date(2000, 1, 1), hasta=date(2020, 12, 31),
        )
        expired.tenant_id = uuid.uuid4()
        repo.get_equipo.return_value = [expired]

        mock_asig_service = MagicMock()
        mock_asig_service._calcular_vigencia.return_value = "VENCIDA"
        mock_asig_service._set_vigencia = MagicMock()

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._tenant_id = uuid.uuid4()

        with pytest.raises(ValueError, match="no tiene asignaciones vigentes"):
            await service.clonar_equipo(
                origen_materia_id=uuid.uuid4(), origen_carrera_id=uuid.uuid4(),
                origen_cohorte_id=uuid.uuid4(),
                destino_materia_id=uuid.uuid4(), destino_carrera_id=uuid.uuid4(),
                destino_cohorte_id=uuid.uuid4(),
                nuevo_desde=date(2026, 1, 1),
            )

    @pytest.mark.asyncio
    async def test_clonar_destination_occupied_raises(self):
        """GIVEN a destination team that already has assignments
        WHEN clonar_equipo() is called
        THEN ValueError with specific message is raised."""
        from app.services.equipo_service import EquipoService
        from app.models.asignacion import Asignacion

        repo = AsyncMock()
        vigente = Asignacion(
            usuario_id=uuid.uuid4(), rol_id=uuid.uuid4(),
            desde=date(2000, 1, 1), hasta=date(2050, 12, 31),
        )
        vigente.tenant_id = uuid.uuid4()
        repo.get_equipo.return_value = [vigente]
        repo.count_equipo.return_value = 3  # Destination occupied

        mock_asig_service = MagicMock()
        mock_asig_service._calcular_vigencia.return_value = "VIGENTE"
        mock_asig_service._set_vigencia = MagicMock()

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._tenant_id = uuid.uuid4()

        with pytest.raises(ValueError, match="ya tiene asignaciones"):
            await service.clonar_equipo(
                origen_materia_id=uuid.uuid4(), origen_carrera_id=uuid.uuid4(),
                origen_cohorte_id=uuid.uuid4(),
                destino_materia_id=uuid.uuid4(), destino_carrera_id=uuid.uuid4(),
                destino_cohorte_id=uuid.uuid4(),
                nuevo_desde=date(2026, 1, 1),
            )


class TestEquipoServiceVigencia:
    """Suite: EquipoService.actualizar_vigencia_equipo()."""

    @pytest.mark.asyncio
    async def test_actualizar_vigencia_success(self):
        """GIVEN a valid team tuple
        WHEN actualizar_vigencia_equipo() is called
        THEN the repo method is called and count returned."""
        from app.services.equipo_service import EquipoService

        repo = AsyncMock()
        repo.update_vigencia_equipo.return_value = 2

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = AsyncMock()
        service._tenant_id = uuid.uuid4()

        result = await service.actualizar_vigencia_equipo(
            materia_id=uuid.uuid4(), carrera_id=uuid.uuid4(), cohorte_id=uuid.uuid4(),
            desde=date(2025, 3, 1), hasta=date(2025, 9, 30),
        )

        repo.update_vigencia_equipo.assert_called_once()
        assert result == 2


class TestEquipoServiceExportar:
    """Suite: EquipoService.exportar_equipo()."""

    @pytest.mark.asyncio
    async def test_exportar_returns_xlsx_bytes(self):
        """GIVEN a team with assignments
        WHEN exportar_equipo() is called
        THEN .xlsx bytes are returned."""
        from app.services.equipo_service import EquipoService
        from app.models.asignacion import Asignacion

        repo = AsyncMock()
        a = Asignacion(
            usuario_id=uuid.uuid4(), rol_id=uuid.uuid4(),
            materia_id=uuid.uuid4(), carrera_id=uuid.uuid4(), cohorte_id=uuid.uuid4(),
            desde=date(2025, 1, 1), hasta=date(2025, 12, 31),
            comisiones=["A"],
        )
        a.tenant_id = uuid.uuid4()
        repo.get_equipo.return_value = [a]

        # Mock session so _resolve_user_names works: await session.execute(q) → mock_result.all() → []
        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        # _set_vigencia is sync — use MagicMock, not AsyncMock
        mock_asig_service = MagicMock()
        mock_asig_service._set_vigencia = MagicMock()

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._session = mock_session
        service._tenant_id = uuid.uuid4()

        result = await service.exportar_equipo(uuid.uuid4(), uuid.uuid4(), uuid.uuid4())

        assert isinstance(result, bytes)
        assert len(result) > 0
        # Should be a valid .xlsx (starts with PK\x03\x04)
        assert result[:2] == b"PK"


class TestEquipoServiceObtenerEquipo:
    """Suite: EquipoService.obtener_equipo()."""

    @pytest.mark.asyncio
    async def test_obtener_equipo_delegates_to_repo(self):
        """GIVEN a team tuple
        WHEN obtener_equipo() is called
        THEN repo.get_equipo() is called and vigencia computed."""
        from app.services.equipo_service import EquipoService

        repo = AsyncMock()
        repo.get_equipo.return_value = []

        mock_asig_service = MagicMock()
        mock_asig_service._set_vigencia = MagicMock()

        service = EquipoService.__new__(EquipoService)
        service._repo = repo
        service._asignacion_service = mock_asig_service
        service._tenant_id = uuid.uuid4()

        materia_id = uuid.uuid4()
        carrera_id = uuid.uuid4()
        cohorte_id = uuid.uuid4()

        result = await service.obtener_equipo(materia_id, carrera_id, cohorte_id)

        repo.get_equipo.assert_called_once_with(materia_id, carrera_id, cohorte_id)
        assert result == []


# ══════════════════════════════════════════════════════════════════════════════
# 3 — Router integration tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEquiposRouter:
    """Suite: /equipos endpoints integration."""

    @pytest.fixture
    def app(self):
        return FastAPI()

    def _make_current_user(self, roles=None):
        from app.schemas.auth import CurrentUser
        return CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=roles or ["COORDINADOR"],
            email="coord@test.com",
            nombre="Coord",
            apellidos="Test",
            estado="ACTIVO",
        )

    async def _mock_get_db(self):
        return AsyncMock(spec=object)

    def _setup_auth(self, app, user, permisos):
        """Set up dependency overrides for auth instead of patching.
        
        Uses ``app.dependency_overrides`` which works even when ``Depends()``
        captured the original function reference at import time — unlike
        ``patch()`` which only changes the module attribute.
        
        Args:
            app: FastAPI app.
            user: CurrentUser to return from get_current_user.
            permisos: Set of permission strings for resolve_effective_permissions
                      (use ``set()`` for empty, never ``None``).
        """
        from app.core.dependencies import get_current_user, get_db

        async def _override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = _override_get_current_user
        app.dependency_overrides[get_db] = self._mock_get_db

        return {
            "resolve_perm": AsyncMock(return_value=permisos),
            "get_alcance": AsyncMock(return_value="global"),
        }

    # ── GET /equipos/mis-equipos ───────────────────────────────────

    async def test_mis_equipos_returns_200_with_auth(self, app):
        """GIVEN an authenticated user with equipos:ver
        WHEN GET /equipos/mis-equipos
        THEN 200 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:ver"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.mis_equipos",
                  new_callable=AsyncMock) as mock_mis_equipos,
        ):
            mock_mis_equipos.return_value = []

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/equipos/mis-equipos")

        assert response.status_code == 200
        app.dependency_overrides.clear()

    async def test_mis_equipos_requires_equipos_ver(self, app):
        """GIVEN a user without equipos:ver
        WHEN GET /equipos/mis-equipos
        THEN 403 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user(roles=["ALUMNO"])
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, set())  # No permissions

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.mis_equipos",
                  new_callable=AsyncMock),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/equipos/mis-equipos")

        assert response.status_code == 403
        app.dependency_overrides.clear()

    async def test_mis_equipos_401_without_auth(self, app):
        """GIVEN no auth token
        WHEN GET /equipos/mis-equipos
        THEN 401 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        app.include_router(equipos_router, prefix="/api/v1")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/equipos/mis-equipos")

        assert response.status_code == 401

    # ── POST /equipos/asignacion-masiva ────────────────────────────

    async def test_asignacion_masiva_201(self, app):
        """GIVEN a valid payload and equipos:asignar permission
        WHEN POST /equipos/asignacion-masiva
        THEN 201 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.asignacion_masiva",
                  new_callable=AsyncMock) as mock_masiva,
            patch("app.api.v1.routers.equipos.audit",
                  new_callable=AsyncMock) as mock_audit,
        ):
            mock_masiva.return_value = []

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/asignacion-masiva",
                    json={
                        "usuario_ids": [str(uuid.uuid4())],
                        "rol_id": str(uuid.uuid4()),
                        "materia_id": str(uuid.uuid4()),
                        "carrera_id": str(uuid.uuid4()),
                        "cohorte_id": str(uuid.uuid4()),
                        "desde": "2025-01-01",
                        "hasta": "2025-12-31",
                    },
                )

        assert response.status_code == 201
        app.dependency_overrides.clear()

    async def test_asignacion_masiva_422_with_invalid_user(self, app):
        """GIVEN a payload with a non-existent user
        WHEN POST /equipos/asignacion-masiva
        THEN 422 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.asignacion_masiva",
                  new_callable=AsyncMock) as mock_masiva,
        ):
            mock_masiva.side_effect = ValueError("Usuarios no encontrados")

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/asignacion-masiva",
                    json={
                        "usuario_ids": [str(uuid.uuid4())],
                        "rol_id": str(uuid.uuid4()),
                        "materia_id": str(uuid.uuid4()),
                        "carrera_id": str(uuid.uuid4()),
                        "cohorte_id": str(uuid.uuid4()),
                        "desde": "2025-01-01",
                    },
                )

        assert response.status_code == 422
        app.dependency_overrides.clear()

    async def test_asignacion_masiva_403_without_permission(self, app):
        """GIVEN a user without equipos:asignar
        WHEN POST /equipos/asignacion-masiva
        THEN 403 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user(roles=["PROFESOR"])
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:ver"})  # Only ver, not asignar

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/asignacion-masiva",
                    json={
                        "usuario_ids": [str(uuid.uuid4())],
                        "rol_id": str(uuid.uuid4()),
                        "materia_id": str(uuid.uuid4()),
                        "carrera_id": str(uuid.uuid4()),
                        "cohorte_id": str(uuid.uuid4()),
                        "desde": "2025-01-01",
                    },
                )

        assert response.status_code == 403
        app.dependency_overrides.clear()

    # ── POST /equipos/clonar ──────────────────────────────────────

    async def test_clonar_201(self, app):
        """GIVEN a valid clone payload
        WHEN POST /equipos/clonar
        THEN 201 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.clonar_equipo",
                  new_callable=AsyncMock) as mock_clonar,
            patch("app.api.v1.routers.equipos.audit",
                  new_callable=AsyncMock) as mock_audit,
        ):
            mock_clonar.return_value = []

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/clonar",
                    json={
                        "origen_materia_id": str(uuid.uuid4()),
                        "origen_carrera_id": str(uuid.uuid4()),
                        "origen_cohorte_id": str(uuid.uuid4()),
                        "destino_materia_id": str(uuid.uuid4()),
                        "destino_carrera_id": str(uuid.uuid4()),
                        "destino_cohorte_id": str(uuid.uuid4()),
                        "nuevo_desde": "2026-01-01",
                        "nuevo_hasta": "2026-07-31",
                    },
                )

        assert response.status_code == 201
        app.dependency_overrides.clear()

    async def test_clonar_409_destination_occupied(self, app):
        """GIVEN a destination that already has assignments
        WHEN POST /equipos/clonar
        THEN 409 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.clonar_equipo",
                  new_callable=AsyncMock) as mock_clonar,
        ):
            mock_clonar.side_effect = ValueError("El equipo destino ya tiene asignaciones")

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/clonar",
                    json={
                        "origen_materia_id": str(uuid.uuid4()),
                        "origen_carrera_id": str(uuid.uuid4()),
                        "origen_cohorte_id": str(uuid.uuid4()),
                        "destino_materia_id": str(uuid.uuid4()),
                        "destino_carrera_id": str(uuid.uuid4()),
                        "destino_cohorte_id": str(uuid.uuid4()),
                        "nuevo_desde": "2026-01-01",
                    },
                )

        assert response.status_code == 409
        app.dependency_overrides.clear()

    async def test_clonar_422_origin_no_vigentes(self, app):
        """GIVEN an origin with no vigentes
        WHEN POST /equipos/clonar
        THEN 422 is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.clonar_equipo",
                  new_callable=AsyncMock) as mock_clonar,
        ):
            mock_clonar.side_effect = ValueError("El equipo origen no tiene asignaciones vigentes")

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post(
                    "/api/v1/equipos/clonar",
                    json={
                        "origen_materia_id": str(uuid.uuid4()),
                        "origen_carrera_id": str(uuid.uuid4()),
                        "origen_cohorte_id": str(uuid.uuid4()),
                        "destino_materia_id": str(uuid.uuid4()),
                        "destino_carrera_id": str(uuid.uuid4()),
                        "destino_cohorte_id": str(uuid.uuid4()),
                        "nuevo_desde": "2026-01-01",
                    },
                )

        assert response.status_code == 422
        app.dependency_overrides.clear()

    # ── PATCH /equipos/{...}/vigencia ────────────────────────────

    async def test_vigencia_200(self, app):
        """GIVEN a valid vigencia update
        WHEN PATCH /equipos/{m}/{c}/{co}/vigencia
        THEN 200 is returned with affected count."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:asignar"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.actualizar_vigencia_equipo",
                  new_callable=AsyncMock) as mock_vigencia,
            patch("app.api.v1.routers.equipos.audit",
                  new_callable=AsyncMock) as mock_audit,
        ):
            mock_vigencia.return_value = 2

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.patch(
                    f"/api/v1/equipos/{uuid.uuid4()}/{uuid.uuid4()}/{uuid.uuid4()}/vigencia",
                    json={"desde": "2025-03-01", "hasta": "2025-09-30"},
                )

        assert response.status_code == 200
        data = response.json()
        assert data["afectadas"] == 2
        app.dependency_overrides.clear()

    # ── GET /equipos/{...}/exportar ───────────────────────────────

    async def test_exportar_200_xlsx(self, app):
        """GIVEN an authenticated user with equipos:ver
        WHEN GET /equipos/{m}/{c}/{co}/exportar
        THEN 200 with .xlsx content is returned."""
        from app.api.v1.routers.equipos import router as equipos_router

        user = self._make_current_user()
        app.include_router(equipos_router, prefix="/api/v1")
        mocks = self._setup_auth(app, user, {"equipos:ver"})

        with (
            patch("app.core.dependencies.resolve_effective_permissions",
                  mocks["resolve_perm"]),
            patch("app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                  mocks["get_alcance"]),
            patch("app.services.equipo_service.EquipoService.exportar_equipo",
                  new_callable=AsyncMock) as mock_export,
        ):
            mock_export.return_value = b"PK\x03\x04fake-xlsx-content"

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(
                    f"/api/v1/equipos/{uuid.uuid4()}/{uuid.uuid4()}/{uuid.uuid4()}/exportar",
                )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert "attachment" in response.headers["content-disposition"]
        assert response.content[:2] == b"PK"
        app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 4 — Schema validation tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEquipoVigenciaUpdateSchema:
    """Suite: EquipoVigenciaUpdate validation."""

    def test_valid_dates(self):
        """GIVEN desde <= hasta
        WHEN EquipoVigenciaUpdate is created
        THEN it's valid."""
        from app.schemas.equipo import EquipoVigenciaUpdate
        schema = EquipoVigenciaUpdate(desde=date(2025, 1, 1), hasta=date(2025, 12, 31))
        assert schema.desde == date(2025, 1, 1)
        assert schema.hasta == date(2025, 12, 31)

    def test_invalid_dates_raises(self):
        """GIVEN desde > hasta
        WHEN EquipoVigenciaUpdate is created
        THEN ValueError is raised."""
        from app.schemas.equipo import EquipoVigenciaUpdate
        with pytest.raises(ValueError, match="desde.*before.*hasta"):
            EquipoVigenciaUpdate(desde=date(2025, 12, 31), hasta=date(2025, 1, 1))

    def test_partial_update_frome_only(self):
        """GIVEN only desde is provided
        WHEN EquipoVigenciaUpdate is created
        THEN it's valid with hasta=None."""
        from app.schemas.equipo import EquipoVigenciaUpdate
        schema = EquipoVigenciaUpdate(desde=date(2025, 1, 1))
        assert schema.desde == date(2025, 1, 1)
        assert schema.hasta is None

    def test_partial_update_hasta_only(self):
        """GIVEN only hasta is provided
        WHEN EquipoVigenciaUpdate is created
        THEN it's valid with desde=None."""
        from app.schemas.equipo import EquipoVigenciaUpdate
        schema = EquipoVigenciaUpdate(hasta=date(2025, 12, 31))
        assert schema.desde is None
        assert schema.hasta == date(2025, 12, 31)

    def test_extra_fields_rejected(self):
        """GIVEN extra fields in the payload
        WHEN EquipoVigenciaUpdate is created
        THEN ValidationError is raised."""
        from pydantic import ValidationError
        from app.schemas.equipo import EquipoVigenciaUpdate
        with pytest.raises(ValidationError):
            EquipoVigenciaUpdate.model_validate({"desde": "2025-01-01", "extra": "field"})


class TestEquipoCreateSchema:
    """Suite: EquipoCreate validation."""

    def test_valid_payload(self):
        """GIVEN a valid payload
        WHEN EquipoCreate is created
        THEN it's valid."""
        from app.schemas.equipo import EquipoCreate
        uid = uuid.uuid4()
        schema = EquipoCreate(
            usuario_ids=[uid],
            rol_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            carrera_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            desde=date(2025, 1, 1),
            hasta=date(2025, 12, 31),
        )
        assert schema.usuario_ids == [uid]
        assert schema.desde == date(2025, 1, 1)

    def test_empty_usuario_ids_raises(self):
        """GIVEN empty usuario_ids list
        WHEN EquipoCreate is created
        THEN ValidationError is raised."""
        from pydantic import ValidationError
        from app.schemas.equipo import EquipoCreate
        with pytest.raises(ValidationError):
            EquipoCreate(
                usuario_ids=[],
                rol_id=uuid.uuid4(),
                materia_id=uuid.uuid4(),
                carrera_id=uuid.uuid4(),
                cohorte_id=uuid.uuid4(),
                desde=date(2025, 1, 1),
            )

    def test_extra_fields_rejected(self):
        """GIVEN extra fields
        WHEN EquipoCreate is validated
        THEN ValidationError is raised."""
        from pydantic import ValidationError
        from app.schemas.equipo import EquipoCreate
        with pytest.raises(ValidationError):
            EquipoCreate.model_validate({
                "usuario_ids": [str(uuid.uuid4())],
                "rol_id": str(uuid.uuid4()),
                "materia_id": str(uuid.uuid4()),
                "carrera_id": str(uuid.uuid4()),
                "cohorte_id": str(uuid.uuid4()),
                "desde": "2025-01-01",
                "extra_field": "bad",
            })
