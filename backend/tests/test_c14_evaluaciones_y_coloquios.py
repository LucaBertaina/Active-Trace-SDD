"""Tests for C-14: Evaluaciones y Coloquios.

Groups:
  6.1 — Models and enums
  6.2 — EvaluacionRepository
  6.3 — TurnoEvaluacionRepository
  6.4 — ReservaEvaluacionRepository
  6.5 — ResultadoEvaluacionRepository
  6.6 — FechaAcademicaRepository
  6.7 — PadronColoquioRepository
  6.8 — EvaluacionService
  6.9 — FechaAcademicaService
  6.10 — Integration (HTTPX)
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoReserva, TipoEvaluacion
from app.models.evaluacion import Evaluacion
from app.models.fecha_academica import FechaAcademica
from app.models.padron_coloquio import PadronColoquio
from app.models.reserva_evaluacion import ReservaEvaluacion
from app.models.resultado_evaluacion import ResultadoEvaluacion
from app.models.tenant import Tenant
from app.models.turno_evaluacion import TurnoEvaluacion
from app.models.user import User
from app.models.materia import Materia
from app.models.cohorte import Cohorte
from app.models.carrera import Carrera
from app.repositories.evaluacion_repository import EvaluacionRepository
from app.repositories.turno_evaluacion_repository import TurnoEvaluacionRepository
from app.repositories.reserva_evaluacion_repository import (
    ReservaEvaluacionRepository,
)
from app.repositories.resultado_evaluacion_repository import (
    ResultadoEvaluacionRepository,
)
from app.repositories.fecha_academica_repository import FechaAcademicaRepository
from app.repositories.padron_coloquio_repository import PadronColoquioRepository
from app.schemas.coloquio import (
    EvaluacionCreate,
    FechaAcademicaCreate,
    FechaAcademicaUpdate,
    TurnoCreate,
)
from app.services.evaluacion_service import EvaluacionService
from app.services.fecha_academica_service import FechaAcademicaService
from app.services.audit_service import (
    AUDIT_COLOQUIO_CONVOCATORIA_CREAR,
    AUDIT_COLOQUIO_RESERVA_CREAR,
    AUDIT_COLOQUIO_RESERVA_CANCELAR,
    AUDIT_COLOQUIO_RESULTADO_REGISTRAR,
    AUDIT_FECHA_ACADEMICA_CREAR,
)


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_tenant(session: AsyncSession) -> Tenant:
    tenant = Tenant(name="Test C14", slug="test-c14")
    session.add(tenant)
    await session.flush()
    return tenant


async def _seed_user(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    *,
    email: str = "alumno@test.com",
    nombre: str = "Alumno",
    apellidos: str = "Test",
) -> User:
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


async def _seed_materia(session: AsyncSession, tenant_id: uuid.UUID) -> Materia:
    materia = Materia(tenant_id=tenant_id, codigo="C14_01", nombre="Test Materia C14")
    session.add(materia)
    await session.flush()
    return materia


async def _seed_carrera(session: AsyncSession, tenant_id: uuid.UUID) -> Carrera:
    carrera = Carrera(tenant_id=tenant_id, codigo="CARR_C14", nombre="Test Carrera C14")
    session.add(carrera)
    await session.flush()
    return carrera


async def _seed_cohorte(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    carrera_id: uuid.UUID,
) -> Cohorte:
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


async def _seed_evaluacion(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    materia_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    *,
    tipo: TipoEvaluacion = TipoEvaluacion.COLOQUIO,
    instancia: str = "Coloquio Final",
) -> Evaluacion:
    ev = Evaluacion(
        tenant_id=tenant_id,
        materia_id=materia_id,
        cohorte_id=cohorte_id,
        tipo=tipo,
        instancia=instancia,
        dias_disponibles=10,
    )
    session.add(ev)
    await session.flush()
    return ev


async def _seed_turno(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    evaluacion_id: uuid.UUID,
    *,
    cupo_maximo: int = 5,
    delta_hours: int = 1,
) -> TurnoEvaluacion:
    t = TurnoEvaluacion(
        tenant_id=tenant_id,
        evaluacion_id=evaluacion_id,
        fecha_hora=datetime(2026, 8, 15, 9, 0, tzinfo=timezone.utc)
        + timedelta(hours=delta_hours),
        cupo_maximo=cupo_maximo,
    )
    session.add(t)
    await session.flush()
    return t


async def _seed_padron(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    evaluacion_id: uuid.UUID,
    alumno_id: uuid.UUID,
) -> PadronColoquio:
    p = PadronColoquio(
        tenant_id=tenant_id,
        evaluacion_id=evaluacion_id,
        alumno_id=alumno_id,
    )
    session.add(p)
    await session.flush()
    return p


# ══════════════════════════════════════════════════════════════════════════════
# 6.1 — Models and enums
# ══════════════════════════════════════════════════════════════════════════════


class TestEnums:
    """Suite: verify enum values are correct."""

    def test_tipo_evaluacion_values(self):
        """GIVEN the TipoEvaluacion enum
        WHEN checking its values
        THEN they match the expected string values."""
        assert TipoEvaluacion.PARCIAL.value == "Parcial"
        assert TipoEvaluacion.TP.value == "TP"
        assert TipoEvaluacion.COLOQUIO.value == "Coloquio"
        assert TipoEvaluacion.RECUPERATORIO.value == "Recuperatorio"

    def test_estado_reserva_values(self):
        """GIVEN the EstadoReserva enum
        WHEN checking its values
        THEN they match the expected string values."""
        assert EstadoReserva.ACTIVA.value == "Activa"
        assert EstadoReserva.CANCELADA.value == "Cancelada"


class TestEvaluacionModel:
    """Suite: verify Evaluacion model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_evaluacion(self, test_session: AsyncSession):
        """GIVEN valid evaluacion data
        WHEN creating an Evaluacion
        THEN it persists with correct field values."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        ev = Evaluacion(
            tenant_id=tenant.id,
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.COLOQUIO,
            instancia="Coloquio Final",
            dias_disponibles=10,
        )
        test_session.add(ev)
        await test_session.flush()

        assert ev.id is not None
        assert ev.tipo == TipoEvaluacion.COLOQUIO
        assert ev.instancia == "Coloquio Final"
        assert ev.dias_disponibles == 10
        assert ev.created_at is not None
        assert ev.deleted_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_evaluacion_repr(self, test_session: AsyncSession):
        """GIVEN an Evaluacion instance
        WHEN calling repr
        THEN it returns a formatted string."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        ev = Evaluacion(
            tenant_id=tenant.id,
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.COLOQUIO,
            instancia="Test",
            dias_disponibles=5,
        )
        test_session.add(ev)
        await test_session.flush()

        r = repr(ev)
        assert "Evaluacion" in r
        assert "Coloquio" in r


class TestTurnoEvaluacionModel:
    """Suite: verify TurnoEvaluacion model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_turno(self, test_session: AsyncSession):
        """GIVEN valid turno data
        WHEN creating a TurnoEvaluacion
        THEN it persists with correct field values."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)

        t = TurnoEvaluacion(
            tenant_id=tenant.id,
            evaluacion_id=ev.id,
            fecha_hora=datetime(2026, 8, 15, 10, 0, tzinfo=timezone.utc),
            cupo_maximo=3,
        )
        test_session.add(t)
        await test_session.flush()

        assert t.id is not None
        assert t.cupo_maximo == 3
        assert t.fecha_hora.hour == 10


class TestReservaEvaluacionModel:
    """Suite: verify ReservaEvaluacion model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_reserva(self, test_session: AsyncSession):
        """GIVEN valid reserva data
        WHEN creating a ReservaEvaluacion
        THEN it persists with default estado Activa."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno = await _seed_user(test_session, tenant.id)

        r = ReservaEvaluacion(
            tenant_id=tenant.id,
            turno_id=turno.id,
            alumno_id=alumno.id,
        )
        test_session.add(r)
        await test_session.flush()

        assert r.id is not None
        assert r.estado == EstadoReserva.ACTIVA


class TestResultadoEvaluacionModel:
    """Suite: verify ResultadoEvaluacion model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_resultado(self, test_session: AsyncSession):
        """GIVEN valid resultado data
        WHEN creating a ResultadoEvaluacion
        THEN it persists with correct nota_final."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        r = ResultadoEvaluacion(
            tenant_id=tenant.id,
            evaluacion_id=ev.id,
            alumno_id=alumno.id,
            nota_final="8",
        )
        test_session.add(r)
        await test_session.flush()

        assert r.id is not None
        assert r.nota_final == "8"


class TestFechaAcademicaModel:
    """Suite: verify FechaAcademica model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_fecha_academica(self, test_session: AsyncSession):
        """GIVEN valid fecha_academica data
        WHEN creating a FechaAcademica
        THEN it persists with correct field values."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        fa = FechaAcademica(
            tenant_id=tenant.id,
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL,
            numero=1,
            periodo="2026-1",
            fecha=date(2026, 8, 15),
            titulo="1er Parcial",
        )
        test_session.add(fa)
        await test_session.flush()

        assert fa.id is not None
        assert fa.tipo == TipoEvaluacion.PARCIAL
        assert fa.titulo == "1er Parcial"
        assert fa.numero == 1


class TestPadronColoquioModel:
    """Suite: verify PadronColoquio model creation."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_padron(self, test_session: AsyncSession):
        """GIVEN valid padron data
        WHEN creating a PadronColoquio
        THEN it persists with correct FKs."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        p = PadronColoquio(
            tenant_id=tenant.id,
            evaluacion_id=ev.id,
            alumno_id=alumno.id,
        )
        test_session.add(p)
        await test_session.flush()

        assert p.id is not None
        assert p.evaluacion_id == ev.id
        assert p.alumno_id == alumno.id


# ══════════════════════════════════════════════════════════════════════════════
# 6.2 — EvaluacionRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestEvaluacionRepository:
    """Suite: EvaluacionRepository CRUD and filters."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_get(self, test_session: AsyncSession):
        """GIVEN an EvaluacionRepository
        WHEN creating and retrieving an evaluacion
        THEN it works with tenant scope."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        repo = EvaluacionRepository(test_session, tenant_id=tenant.id)
        ev = Evaluacion(
            tenant_id=tenant.id,
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL,
            instancia="1er Parcial",
            dias_disponibles=5,
        )
        created = await repo.create(ev)
        assert created.id is not None

        fetched = await repo.get(created.id)
        assert fetched is not None
        assert fetched.tipo == TipoEvaluacion.PARCIAL

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_filtered_by_tipo(self, test_session: AsyncSession):
        """GIVEN evaluaciones of different tipos
        WHEN filtering by tipo
        THEN only matching results are returned."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        repo = EvaluacionRepository(test_session, tenant_id=tenant.id)
        for tipo in [TipoEvaluacion.PARCIAL, TipoEvaluacion.COLOQUIO, TipoEvaluacion.TP]:
            ev = Evaluacion(
                tenant_id=tenant.id, materia_id=materia.id, cohorte_id=cohorte.id,
                tipo=tipo, instancia=f"Test {tipo.value}",
            )
            await repo.create(ev)

        result = await repo.get_many_filtered(tipo=TipoEvaluacion.PARCIAL)
        assert len(result) == 1
        assert result[0].tipo == TipoEvaluacion.PARCIAL

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete(self, test_session: AsyncSession):
        """GIVEN an evaluacion
        WHEN soft-deleting it
        THEN it is not returned by default get."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        repo = EvaluacionRepository(test_session, tenant_id=tenant.id)
        ev = Evaluacion(
            tenant_id=tenant.id, materia_id=materia.id, cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.COLOQUIO, instancia="Test",
        )
        created = await repo.create(ev)
        await repo.soft_delete(created.id)

        fetched = await repo.get(created.id)
        assert fetched is None


# ══════════════════════════════════════════════════════════════════════════════
# 6.3 — TurnoEvaluacionRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestTurnoEvaluacionRepository:
    """Suite: TurnoEvaluacionRepository CRUD and locks."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_get_by_evaluacion(self, test_session: AsyncSession):
        """GIVEN turnos for an evaluacion
        WHEN getting by evaluacion_id
        THEN they are returned ordered by fecha_hora."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)

        repo = TurnoEvaluacionRepository(test_session, tenant_id=tenant.id)
        t1 = await _seed_turno(test_session, tenant.id, ev.id, delta_hours=1)
        t2 = await _seed_turno(test_session, tenant.id, ev.id, delta_hours=2)

        turnos = await repo.get_by_evaluacion(ev.id)
        assert len(turnos) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_bulk_create(self, test_session: AsyncSession):
        """GIVEN a list of TurnoEvaluacion objects
        WHEN calling bulk_create
        THEN all are persisted."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)

        repo = TurnoEvaluacionRepository(test_session, tenant_id=tenant.id)
        ts = [
            TurnoEvaluacion(
                tenant_id=tenant.id, evaluacion_id=ev.id,
                fecha_hora=datetime(2026, 8, 15, 10, 0, tzinfo=timezone.utc),
                cupo_maximo=5,
            ),
            TurnoEvaluacion(
                tenant_id=tenant.id, evaluacion_id=ev.id,
                fecha_hora=datetime(2026, 8, 15, 11, 0, tzinfo=timezone.utc),
                cupo_maximo=3,
            ),
        ]
        created = await repo.bulk_create(ts)
        assert len(created) == 2
        assert created[0].cupo_maximo == 5

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_bulk_create_empty(self, test_session: AsyncSession):
        """GIVEN an empty list
        WHEN calling bulk_create
        THEN it returns an empty list."""
        repo = TurnoEvaluacionRepository(test_session)
        result = await repo.bulk_create([])
        assert result == []

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_with_lock(self, test_session: AsyncSession):
        """GIVEN a turno in the DB
        WHEN calling get_with_lock
        THEN the turno is returned with FOR UPDATE lock."""
        from sqlalchemy import text

        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)

        turno = await _seed_turno(test_session, tenant.id, ev.id)

        repo = TurnoEvaluacionRepository(test_session, tenant_id=tenant.id)
        locked = await repo.get_with_lock(turno.id)
        assert locked is not None
        assert locked.id == turno.id

        # Non-existent returns None
        not_found = await repo.get_with_lock(uuid.uuid4())
        assert not_found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_turno(self, test_session: AsyncSession):
        """GIVEN a turno
        WHEN soft-deleting it
        THEN get_by_evaluacion excludes it."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)

        repo = TurnoEvaluacionRepository(test_session, tenant_id=tenant.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        await repo.soft_delete(turno.id)

        turnos = await repo.get_by_evaluacion(ev.id)
        assert len(turnos) == 0


# ══════════════════════════════════════════════════════════════════════════════
# 6.4 — ReservaEvaluacionRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestReservaEvaluacionRepository:
    """Suite: ReservaEvaluacionRepository CRUD and constraints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_count(self, test_session: AsyncSession):
        """GIVEN active reservations for a turno
        WHEN counting by turno
        THEN the count is correct."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno1 = await _seed_user(test_session, tenant.id, email="a1@test.com")
        alumno2 = await _seed_user(test_session, tenant.id, email="a2@test.com")

        repo = ReservaEvaluacionRepository(test_session, tenant_id=tenant.id)
        r1 = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno1.id)
        r2 = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno2.id)
        await repo.create(r1)
        await repo.create(r2)

        count = await repo.count_activas_by_turno(turno.id)
        assert count == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_alumno_y_evaluacion(self, test_session: AsyncSession):
        """GIVEN a student with a reservation in an evaluacion
        WHEN querying by alumno_id and evaluacion_id
        THEN the reservation is found."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = ReservaEvaluacionRepository(test_session, tenant_id=tenant.id)
        r = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno.id)
        await repo.create(r)

        reservas = await repo.get_by_alumno_y_evaluacion(alumno.id, ev.id)
        assert len(reservas) == 1
        assert reservas[0].alumno_id == alumno.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cancel_reserva(self, test_session: AsyncSession):
        """GIVEN an active reservation
        WHEN cancelling it
        THEN its estado changes to Cancelada."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = ReservaEvaluacionRepository(test_session, tenant_id=tenant.id)
        r = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno.id)
        created = await repo.create(r)

        cancelled = await repo.cancel(created.id)
        assert cancelled is not None
        assert cancelled.estado == EstadoReserva.CANCELADA

        # Count should be 0 after cancel
        count = await repo.count_activas_by_turno(turno.id)
        assert count == 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_unique_constraint_turno_alumno(self, test_session: AsyncSession):
        """GIVEN an existing reservation for (turno_id, alumno_id)
        WHEN creating another with the same pair
        THEN the DB raises an integrity error."""
        import asyncpg
        from sqlalchemy.exc import IntegrityError

        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = ReservaEvaluacionRepository(test_session, tenant_id=tenant.id)
        r1 = ReservaEvaluacion(
            tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno.id,
        )
        await repo.create(r1)

        r2 = ReservaEvaluacion(
            tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno.id,
        )
        with pytest.raises(IntegrityError):
            await repo.create(r2)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_turno(self, test_session: AsyncSession):
        """GIVEN reservations for a turno
        WHEN calling get_by_turno
        THEN all matching reservations are returned."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        turno = await _seed_turno(test_session, tenant.id, ev.id)
        alumno1 = await _seed_user(test_session, tenant.id, email="a1@test.com")
        alumno2 = await _seed_user(test_session, tenant.id, email="a2@test.com")

        repo = ReservaEvaluacionRepository(test_session, tenant_id=tenant.id)
        r1 = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno1.id)
        r2 = ReservaEvaluacion(tenant_id=tenant.id, turno_id=turno.id, alumno_id=alumno2.id)
        await repo.create(r1)
        await repo.create(r2)

        reservas = await repo.get_by_turno(turno.id)
        assert len(reservas) == 2


# ══════════════════════════════════════════════════════════════════════════════
# 6.5 — ResultadoEvaluacionRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestResultadoEvaluacionRepository:
    """Suite: ResultadoEvaluacionRepository CRUD and upsert."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_upsert(self, test_session: AsyncSession):
        """GIVEN a fresh alumno-evaluacion pair
        WHEN upserting a result
        THEN it creates a new record."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = ResultadoEvaluacionRepository(test_session, tenant_id=tenant.id)
        result = await repo.upsert(ev.id, alumno.id, "8")
        assert result.id is not None
        assert result.nota_final == "8"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_upsert_updates_existing(self, test_session: AsyncSession):
        """GIVEN an existing resultado
        WHEN upserting with a new nota_final
        THEN it updates the existing record."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = ResultadoEvaluacionRepository(test_session, tenant_id=tenant.id)
        await repo.upsert(ev.id, alumno.id, "8")
        updated = await repo.upsert(ev.id, alumno.id, "10")

        assert updated.nota_final == "10"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_evaluacion(self, test_session: AsyncSession):
        """GIVEN multiple resultados for an evaluacion
        WHEN getting by evaluacion_id
        THEN all are returned."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno1 = await _seed_user(test_session, tenant.id, email="a1@test.com")
        alumno2 = await _seed_user(test_session, tenant.id, email="a2@test.com")

        repo = ResultadoEvaluacionRepository(test_session, tenant_id=tenant.id)
        await repo.upsert(ev.id, alumno1.id, "8")
        await repo.upsert(ev.id, alumno2.id, "Satisfactorio")

        results = await repo.get_by_evaluacion(ev.id)
        assert len(results) == 2


# ══════════════════════════════════════════════════════════════════════════════
# 6.6 — FechaAcademicaRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestFechaAcademicaRepository:
    """Suite: FechaAcademicaRepository CRUD and filters."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_and_get_many_filtered(self, test_session: AsyncSession):
        """GIVEN fechas academicas for different materias
        WHEN filtering by materia_id
        THEN only matching results are returned."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia1 = await _seed_materia(test_session, tenant.id)
        materia2 = Materia(tenant_id=tenant.id, codigo="C14_02", nombre="Materia 2")
        test_session.add(materia2)
        await test_session.flush()

        repo = FechaAcademicaRepository(test_session, tenant_id=tenant.id)
        for i, m in enumerate([materia1, materia2]):
            fa = FechaAcademica(
                tenant_id=tenant.id, materia_id=m.id, cohorte_id=cohorte.id,
                tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
                fecha=date(2026, 8, 15), titulo=f"Parcial {i}",
            )
            await repo.create(fa)

        result = await repo.get_many_filtered(materia_id=materia1.id)
        assert len(result) == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_fecha(self, test_session: AsyncSession):
        """GIVEN a fecha academica
        WHEN updating its titulo
        THEN the change is persisted."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        repo = FechaAcademicaRepository(test_session, tenant_id=tenant.id)
        fa = FechaAcademica(
            tenant_id=tenant.id, materia_id=materia.id, cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
            fecha=date(2026, 8, 15), titulo="Original",
        )
        created = await repo.create(fa)

        updated = await repo.update_fecha(created.id, titulo="Actualizado")
        assert updated is not None
        assert updated.titulo == "Actualizado"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete(self, test_session: AsyncSession):
        """GIVEN a fecha academica
        WHEN soft-deleting it
        THEN it is not returned by default."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        repo = FechaAcademicaRepository(test_session, tenant_id=tenant.id)
        fa = FechaAcademica(
            tenant_id=tenant.id, materia_id=materia.id, cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
            fecha=date(2026, 8, 15), titulo="Test",
        )
        created = await repo.create(fa)
        await repo.soft_delete(created.id)

        fetched = await repo.get(created.id)
        assert fetched is None


# ══════════════════════════════════════════════════════════════════════════════
# 6.7 — PadronColoquioRepository
# ══════════════════════════════════════════════════════════════════════════════


class TestPadronColoquioRepository:
    """Suite: PadronColoquioRepository CRUD and bulk operations."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_bulk_create_and_count(self, test_session: AsyncSession):
        """GIVEN a list of PadronColoquio entries
        WHEN calling bulk_create
        THEN they are persisted and can be counted."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno1 = await _seed_user(test_session, tenant.id, email="a1@test.com")
        alumno2 = await _seed_user(test_session, tenant.id, email="a2@test.com")

        repo = PadronColoquioRepository(test_session, tenant_id=tenant.id)
        entries = [
            PadronColoquio(tenant_id=tenant.id, evaluacion_id=ev.id, alumno_id=alumno1.id),
            PadronColoquio(tenant_id=tenant.id, evaluacion_id=ev.id, alumno_id=alumno2.id),
        ]
        created = await repo.bulk_create(entries)
        assert len(created) == 2

        count = await repo.count_by_evaluacion(ev.id)
        assert count == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_bulk_create_ignores_duplicates(self, test_session: AsyncSession):
        """GIVEN an existing padron entry
        WHEN bulk_create includes the same alumno
        THEN the duplicate is ignored."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        repo = PadronColoquioRepository(test_session, tenant_id=tenant.id)
        entry = PadronColoquio(tenant_id=tenant.id, evaluacion_id=ev.id, alumno_id=alumno.id)
        await repo.bulk_create([entry])

        # Try to create the same again
        dup = PadronColoquio(tenant_id=tenant.id, evaluacion_id=ev.id, alumno_id=alumno.id)
        result = await repo.bulk_create([dup])
        assert len(result) == 0  # No new records created

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_exists(self, test_session: AsyncSession):
        """GIVEN a padron entry
        WHEN checking exists
        THEN it returns True for that alumno."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        await _seed_padron(test_session, tenant.id, ev.id, alumno.id)

        repo = PadronColoquioRepository(test_session, tenant_id=tenant.id)
        assert await repo.exists(ev.id, alumno.id) is True
        assert await repo.exists(ev.id, uuid.uuid4()) is False

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_convocado(self, test_session: AsyncSession):
        """GIVEN a padron entry
        WHEN deleting a convocado
        THEN it is soft-deleted."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        ev = await _seed_evaluacion(test_session, tenant.id, materia.id, cohorte.id)
        alumno = await _seed_user(test_session, tenant.id)

        await _seed_padron(test_session, tenant.id, ev.id, alumno.id)

        repo = PadronColoquioRepository(test_session, tenant_id=tenant.id)
        deleted = await repo.delete_convocado(ev.id, alumno.id)
        assert deleted is True

        assert await repo.exists(ev.id, alumno.id) is False


# ══════════════════════════════════════════════════════════════════════════════
# 6.8 — EvaluacionService
# ══════════════════════════════════════════════════════════════════════════════


class TestEvaluacionService:
    """Suite: EvaluacionService business logic."""

    # ── Helpers ──────────────────────────────────────────────────────────────

    async def _setup_full_context(
        self, test_session: AsyncSession,
    ) -> dict:
        """Seed tenant, materia, cohorte, user, and return their IDs."""
        tenant = await _seed_tenant(test_session)
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)
        alumno = await _seed_user(test_session, tenant.id)
        actor = await _seed_user(
            test_session, tenant.id,
            email="profesor@test.com", nombre="Profesor", apellidos="Actor",
        )
        return {
            "tenant_id": tenant.id,
            "materia_id": materia.id,
            "cohorte_id": cohorte.id,
            "alumno_id": alumno.id,
            "actor_id": actor.id,
        }

    # ── Crear convocatoria ──────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_convocatoria_with_turnos(self, test_session: AsyncSession):
        """GIVEN a valid EvaluacionCreate with turnos
        WHEN calling crear_convocatoria
        THEN the evaluacion and turnos are created."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        data = EvaluacionCreate(
            materia_id=ctx["materia_id"],
            cohorte_id=ctx["cohorte_id"],
            tipo=TipoEvaluacion.COLOQUIO,
            instancia="Coloquio Final",
            dias_disponibles=10,
            turnos=[
                TurnoCreate(
                    fecha_hora=datetime(2026, 8, 15, 9, 0, tzinfo=timezone.utc),
                    cupo_maximo=5,
                ),
                TurnoCreate(
                    fecha_hora=datetime(2026, 8, 15, 10, 0, tzinfo=timezone.utc),
                    cupo_maximo=3,
                ),
            ],
        )
        evaluacion = await svc.crear_convocatoria(data, actor_id=ctx["actor_id"])

        assert evaluacion.id is not None
        assert evaluacion.tipo == TipoEvaluacion.COLOQUIO

        # Verify turnos were created
        turno_repo = TurnoEvaluacionRepository(test_session, tenant_id=tenant_id)
        turnos = await turno_repo.get_by_evaluacion(evaluacion.id)
        assert len(turnos) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_convocatoria_sin_turnos_rechazada(self, test_session: AsyncSession):
        """GIVEN an EvaluacionCreate without turnos
        WHEN calling crear_convocatoria
        THEN it raises 422."""
        ctx = await self._setup_full_context(test_session)

        svc = EvaluacionService(test_session, tenant_id=ctx["tenant_id"])
        data = EvaluacionCreate(
            materia_id=ctx["materia_id"],
            cohorte_id=ctx["cohorte_id"],
            tipo=TipoEvaluacion.COLOQUIO,
            instancia="Sin turnos",
            turnos=[],
        )
        with pytest.raises(HTTPException) as exc:
            await svc.crear_convocatoria(data, actor_id=ctx["actor_id"])
        assert exc.value.status_code == 422

    # ── Importar convocados ─────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_importar_convocados_exitoso(self, test_session: AsyncSession):
        """GIVEN an evaluacion and valid alumno_ids
        WHEN calling importar_convocados
        THEN the students are added to PadronColoquio."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        alumno2 = await _seed_user(
            test_session, tenant_id, email="a2@test.com",
        )

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        count = await svc.importar_convocados(
            ev.id, [ctx["alumno_id"], alumno2.id],
        )
        assert count == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_importar_convocados_ignora_duplicados(self, test_session: AsyncSession):
        """GIVEN an already convened student
        WHEN importing that student again
        THEN the duplicate is ignored."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        count = await svc.importar_convocados(ev.id, [ctx["alumno_id"]])
        assert count == 0

    # ── Reserva turno ───────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reservar_turno_exitoso(self, test_session: AsyncSession):
        """GIVEN a convened student and a turno with cupo
        WHEN reserving
        THEN a ReservaEvaluacion is created."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        reserva = await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        assert reserva is not None
        assert reserva.estado == EstadoReserva.ACTIVA
        assert reserva.alumno_id == ctx["alumno_id"]

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reservar_turno_sin_cupo_rechazado(self, test_session: AsyncSession):
        """GIVEN a turno with cupo_maximo=1 already occupied
        WHEN another student tries to reserve
        THEN it raises 409."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id, cupo_maximo=1)
        alumno2 = await _seed_user(test_session, tenant_id, email="a2@test.com")
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])
        await _seed_padron(test_session, tenant_id, ev.id, alumno2.id)

        # First reservation fills the cupo
        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        # Second should fail
        with pytest.raises(HTTPException) as exc:
            await svc.reservar_turno(
                ev.id, turno.id, alumno2.id, actor_id=alumno2.id,
            )
        assert exc.value.status_code == 409

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reservar_turno_doble_reserva_rechazada(self, test_session: AsyncSession):
        """GIVEN a student with an active reservation in an evaluacion
        WHEN trying to reserve another turno in the same evaluacion
        THEN it raises 409."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno1 = await _seed_turno(test_session, tenant_id, ev.id, delta_hours=1)
        turno2 = await _seed_turno(test_session, tenant_id, ev.id, delta_hours=2)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno1.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        with pytest.raises(HTTPException) as exc:
            await svc.reservar_turno(
                ev.id, turno2.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
            )
        assert exc.value.status_code == 409

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reservar_turno_alumno_no_convocado(self, test_session: AsyncSession):
        """GIVEN a student not in PadronColoquio
        WHEN trying to reserve a turno
        THEN it raises 403."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        with pytest.raises(HTTPException) as exc:
            await svc.reservar_turno(
                ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
            )
        assert exc.value.status_code == 403

    # ── Cancelar reserva ────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cancelar_reserva_propia(self, test_session: AsyncSession):
        """GIVEN a student's own reservation
        WHEN cancelling it
        THEN the estado changes to Cancelada."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        reserva = await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        cancelled = await svc.cancelar_reserva(
            reserva.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        assert cancelled.estado == EstadoReserva.CANCELADA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cancelar_reserva_ajena_rechazada(self, test_session: AsyncSession):
        """GIVEN another student's reservation
        WHEN trying to cancel it
        THEN it raises 403."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        reserva = await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        otro_alumno = await _seed_user(test_session, tenant_id, email="otro@test.com")
        with pytest.raises(HTTPException) as exc:
            await svc.cancelar_reserva(
                reserva.id, otro_alumno.id, actor_id=otro_alumno.id,
            )
        assert exc.value.status_code == 403

    # ── Resultados ──────────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_registrar_resultados_batch(self, test_session: AsyncSession):
        """GIVEN an evaluacion with students who have reservations
        WHEN registering results in batch
        THEN the results are created."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        count = await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
            actor_id=ctx["actor_id"],
        )
        assert count == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_registrar_resultados_sin_reserva_rechazado(self, test_session: AsyncSession):
        """GIVEN an alumno without a reservation
        WHEN registering a result for them
        THEN it raises 422."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        with pytest.raises(HTTPException) as exc:
            await svc.registrar_resultados(
                ev.id,
                [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
                actor_id=ctx["actor_id"],
            )
        assert exc.value.status_code == 422

    # ── Metricas ────────────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_metricas(self, test_session: AsyncSession):
        """GIVEN some evaluacion data in the tenant
        WHEN calling obtener_metricas
        THEN it returns correct counts."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        metrics = await svc.obtener_metricas()
        assert metrics["total_alumnos"] == 0
        assert metrics["instancias_activas"] == 0
        assert metrics["reservas_activas"] == 0
        assert metrics["notas_registradas"] == 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_metricas_con_datos(self, test_session: AsyncSession):
        """GIVEN evaluacion, padron, and reserva data
        WHEN calling obtener_metricas
        THEN it returns non-zero counts."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
            actor_id=ctx["actor_id"],
        )

        metrics = await svc.obtener_metricas()
        assert metrics["total_alumnos"] == 1
        assert metrics["instancias_activas"] == 1
        assert metrics["reservas_activas"] == 1
        assert metrics["notas_registradas"] == 1

    # ── Auditoría ──────────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_en_crear_convocatoria(self, test_session: AsyncSession):
        """GIVEN a convocatoria creation
        WHEN the service creates it
        THEN an audit log entry is created."""
        from app.models.audit_log import AuditLog

        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        data = EvaluacionCreate(
            materia_id=ctx["materia_id"],
            cohorte_id=ctx["cohorte_id"],
            tipo=TipoEvaluacion.COLOQUIO,
            instancia="Coloquio Audit",
            dias_disponibles=5,
            turnos=[TurnoCreate(
                fecha_hora=datetime(2026, 8, 15, 9, 0, tzinfo=timezone.utc),
                cupo_maximo=5,
            )],
        )
        await svc.crear_convocatoria(data, actor_id=ctx["alumno_id"])

        # Check audit log
        from sqlalchemy import select
        result = await test_session.execute(
            select(AuditLog).where(AuditLog.accion == AUDIT_COLOQUIO_CONVOCATORIA_CREAR),
        )
        entries = list(result.unique().scalars().all())
        assert len(entries) >= 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_en_reservar_turno(self, test_session: AsyncSession):
        """GIVEN a reservation creation
        WHEN the service creates it
        THEN an audit log entry is created."""
        from app.models.audit_log import AuditLog

        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        from sqlalchemy import select
        result = await test_session.execute(
            select(AuditLog).where(AuditLog.accion == AUDIT_COLOQUIO_RESERVA_CREAR),
        )
        entries = list(result.unique().scalars().all())
        assert len(entries) >= 1

    # ── Disponibles para ALUMNO ──────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_disponibles_para_alumno(self, test_session: AsyncSession):
        """GIVEN an alumno convened to an evaluacion with available turnos
        WHEN calling listar_disponibles_para_alumno
        THEN the evaluacion appears with turno info."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        disponibles = await svc.listar_disponibles_para_alumno(ctx["alumno_id"])
        assert len(disponibles) == 1
        assert disponibles[0]["id"] == ev.id
        assert len(disponibles[0]["turnos"]) == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_disponibles_sin_cupo_excluye(self, test_session: AsyncSession):
        """GIVEN a turno with all cupos occupied
        WHEN the student checks disponibles
        THEN the evaluacion is excluded."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id, cupo_maximo=1)

        # Create another alumno and fill the cupo
        otro_alumno = await _seed_user(test_session, tenant_id, email="otro@test.com")
        await _seed_padron(test_session, tenant_id, ev.id, otro_alumno.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, otro_alumno.id, actor_id=otro_alumno.id,
        )

        disponibles = await svc.listar_disponibles_para_alumno(ctx["alumno_id"])
        assert len(disponibles) == 0

    # ── Resultados ──────────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_resultados(self, test_session: AsyncSession):
        """GIVEN a registered result for an evaluacion
        WHEN calling obtener_resultados
        THEN the results are returned with alumno data."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
            actor_id=ctx["actor_id"],
        )

        resultados = await svc.obtener_resultados(ev.id)
        assert len(resultados) == 1
        assert resultados[0]["nota_final"] == "8"
        assert resultados[0]["alumno_id"] == ctx["alumno_id"]

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_resultados_upsert(self, test_session: AsyncSession):
        """GIVEN a registered result that gets updated
        WHEN calling registrar_resultados again with same alumno
        THEN the nota_final is updated, not duplicated."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
            actor_id=ctx["actor_id"],
        )
        await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "10"}],
            actor_id=ctx["actor_id"],
        )

        resultados = await svc.obtener_resultados(ev.id)
        assert len(resultados) == 1
        assert resultados[0]["nota_final"] == "10"

    # ── Agenda ──────────────────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_agenda_sin_filtros(self, test_session: AsyncSession):
        """GIVEN an active reservation in the tenant
        WHEN calling obtener_agenda without filters
        THEN all active reservations are returned."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        agenda = await svc.obtener_agenda()
        assert len(agenda) == 1
        assert agenda[0]["alumno_id"] == ctx["alumno_id"]
        assert agenda[0]["estado"] == EstadoReserva.ACTIVA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_agenda_filtrada_por_materia(self, test_session: AsyncSession):
        """GIVEN reservations for two different materias
        WHEN filtering by materia_id
        THEN only matching items are returned."""
        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        agenda_filtrada = await svc.obtener_agenda(materia_id=ctx["materia_id"])
        assert len(agenda_filtrada) == 1

        agenda_vacia = await svc.obtener_agenda(materia_id=uuid.uuid4())
        assert len(agenda_vacia) == 0

    # ── Auditoría adicional ─────────────────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_en_cancelar_reserva(self, test_session: AsyncSession):
        """GIVEN a cancelled reservation
        WHEN the service cancels it
        THEN an audit log entry is created."""
        from app.models.audit_log import AuditLog
        from sqlalchemy import select

        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        reserva = await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        await svc.cancelar_reserva(
            reserva.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )

        result = await test_session.execute(
            select(AuditLog).where(AuditLog.accion == AUDIT_COLOQUIO_RESERVA_CANCELAR),
        )
        entries = list(result.unique().scalars().all())
        assert len(entries) >= 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_en_registrar_resultados(self, test_session: AsyncSession):
        """GIVEN results registered in batch
        WHEN the service registers them
        THEN an audit log entry is created."""
        from app.models.audit_log import AuditLog
        from sqlalchemy import select

        ctx = await self._setup_full_context(test_session)
        tenant_id = ctx["tenant_id"]

        ev = await _seed_evaluacion(
            test_session, tenant_id, ctx["materia_id"], ctx["cohorte_id"],
        )
        turno = await _seed_turno(test_session, tenant_id, ev.id)
        await _seed_padron(test_session, tenant_id, ev.id, ctx["alumno_id"])

        svc = EvaluacionService(test_session, tenant_id=tenant_id)
        await svc.reservar_turno(
            ev.id, turno.id, ctx["alumno_id"], actor_id=ctx["alumno_id"],
        )
        await svc.registrar_resultados(
            ev.id,
            [{"alumno_id": ctx["alumno_id"], "nota_final": "8"}],
            actor_id=ctx["actor_id"],
        )

        result = await test_session.execute(
            select(AuditLog).where(AuditLog.accion == AUDIT_COLOQUIO_RESULTADO_REGISTRAR),
        )
        entries = list(result.unique().scalars().all())
        assert len(entries) >= 1


# ══════════════════════════════════════════════════════════════════════════════
# 6.9 — FechaAcademicaService
# ══════════════════════════════════════════════════════════════════════════════


class TestFechaAcademicaService:
    """Suite: FechaAcademicaService CRUD and audit."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_fecha_academica(self, test_session: AsyncSession):
        """GIVEN valid FechaAcademicaCreate data
        WHEN calling crear
        THEN a new FechaAcademica is created and audit logged."""
        from app.models.audit_log import AuditLog
        from sqlalchemy import select

        tenant = await _seed_tenant(test_session)
        actor = await _seed_user(test_session, tenant.id, email="fa@test.com")
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        svc = FechaAcademicaService(test_session, tenant_id=tenant.id)
        data = FechaAcademicaCreate(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL,
            numero=1,
            periodo="2026-1",
            fecha=date(2026, 8, 15),
            titulo="1er Parcial",
        )
        fa = await svc.crear(data, actor_id=actor.id)
        assert fa.id is not None
        assert fa.titulo == "1er Parcial"

        # Verify audit logged
        result = await test_session.execute(
            select(AuditLog).where(AuditLog.accion == AUDIT_FECHA_ACADEMICA_CREAR),
        )
        entries = list(result.unique().scalars().all())
        assert len(entries) >= 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_con_filtros(self, test_session: AsyncSession):
        """GIVEN multiple fechas academicas
        WHEN listing with materia filter
        THEN only matching fechas are returned."""
        tenant = await _seed_tenant(test_session)
        actor = await _seed_user(test_session, tenant.id, email="fa-list@test.com")
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia1 = await _seed_materia(test_session, tenant.id)
        materia2 = Materia(tenant_id=tenant.id, codigo="C14_M2", nombre="Materia 2")
        test_session.add(materia2)
        await test_session.flush()

        svc = FechaAcademicaService(test_session, tenant_id=tenant.id)
        for m_id in [materia1.id, materia2.id]:
            await svc.crear(FechaAcademicaCreate(
                materia_id=m_id, cohorte_id=cohorte.id,
                tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
                fecha=date(2026, 8, 15), titulo="Test",
            ), actor_id=actor.id)

        result = await svc.listar(materia_id=materia1.id)
        assert len(result) == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_inexistente_404(self, test_session: AsyncSession):
        """GIVEN a non-existent fecha_id
        WHEN calling obtener
        THEN it raises 404."""
        svc = FechaAcademicaService(test_session, tenant_id=uuid.uuid4())
        with pytest.raises(HTTPException) as exc:
            await svc.obtener(uuid.uuid4())
        assert exc.value.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_actualizar(self, test_session: AsyncSession):
        """GIVEN an existing fecha academica
        WHEN updating its titulo
        THEN the change is persisted."""
        tenant = await _seed_tenant(test_session)
        actor = await _seed_user(test_session, tenant.id, email="fa-upd@test.com")
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        svc = FechaAcademicaService(test_session, tenant_id=tenant.id)
        fa = await svc.crear(FechaAcademicaCreate(
            materia_id=materia.id, cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
            fecha=date(2026, 8, 15), titulo="Original",
        ), actor_id=actor.id)

        updated = await svc.actualizar(fa.id, FechaAcademicaUpdate(titulo="Actualizado"))
        assert updated.titulo == "Actualizado"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_eliminar(self, test_session: AsyncSession):
        """GIVEN a fecha academica
        WHEN soft-deleting it
        THEN it is no longer returned by obtener."""
        tenant = await _seed_tenant(test_session)
        actor = await _seed_user(test_session, tenant.id, email="fa-del@test.com")
        carrera = await _seed_carrera(test_session, tenant.id)
        cohorte = await _seed_cohorte(test_session, tenant.id, carrera.id)
        materia = await _seed_materia(test_session, tenant.id)

        svc = FechaAcademicaService(test_session, tenant_id=tenant.id)
        fa = await svc.crear(FechaAcademicaCreate(
            materia_id=materia.id, cohorte_id=cohorte.id,
            tipo=TipoEvaluacion.PARCIAL, numero=1, periodo="2026-1",
            fecha=date(2026, 8, 15), titulo="Test",
        ), actor_id=actor.id)

        await svc.eliminar(fa.id)
        with pytest.raises(HTTPException) as exc:
            await svc.obtener(fa.id)
        assert exc.value.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# 6.10 — Integration (HTTPX)
# ══════════════════════════════════════════════════════════════════════════════


class TestIntegration:
    """Suite: Integration tests via HTTPX async client."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_fechas_academicas_returns_200(self, async_client):
        """GIVEN a valid async client with auth override
        WHEN GET /api/v1/coloquios/fechas-academicas
        THEN it returns 200."""
        response = await async_client.get("/api/v1/coloquios/fechas-academicas")
        assert response.status_code == 200

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_coloquios_returns_200(self, async_client):
        """GIVEN a valid async client
        WHEN GET /api/v1/coloquios
        THEN it returns 200."""
        response = await async_client.get("/api/v1/coloquios")
        assert response.status_code == 200

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_coloquios_disponibles_returns_403_without_alumno_role(
        self, async_client,
    ):
        """GIVEN a client without evaluaciones:reservar permission
        WHEN GET /api/v1/coloquios/disponibles
        THEN it returns 403."""
        response = await async_client.get("/api/v1/coloquios/disponibles")
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_coloquios_metricas_returns_403_without_admin_role(
        self, async_client,
    ):
        """GIVEN a client without estructura:gestionar permission
        WHEN GET /api/v1/coloquios/metricas
        THEN it returns 403."""
        response = await async_client.get("/api/v1/coloquios/metricas")
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_coloquios_agenda_returns_403_without_admin_role(
        self, async_client,
    ):
        """GIVEN a client without estructura:gestionar permission
        WHEN GET /api/v1/coloquios/agenda
        THEN it returns 403."""
        response = await async_client.get("/api/v1/coloquios/agenda")
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_post_fechas_academicas_returns_403_without_permission(
        self, async_client,
    ):
        """GIVEN a client without estructura:gestionar
        WHEN POST /api/v1/coloquios/fechas-academicas
        THEN it returns 403."""
        response = await async_client.post(
            "/api/v1/coloquios/fechas-academicas",
            json={"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4()),
                  "tipo": "Parcial", "numero": 1, "periodo": "2026-1",
                  "fecha": "2026-08-15", "titulo": "Test"},
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_post_coloquios_returns_403_without_permission(self, async_client):
        """GIVEN a client without estructura:gestionar
        WHEN POST /api/v1/coloquios
        THEN it returns 403."""
        response = await async_client.post(
            "/api/v1/coloquios",
            json={"materia_id": str(uuid.uuid4()),
                  "cohorte_id": str(uuid.uuid4()),
                  "tipo": "Coloquio", "instancia": "Test",
                  "turnos": []},
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_coloquios_404(self, async_client):
        """GIVEN a non-existent evaluacion ID
        WHEN GET /api/v1/coloquios/{id}
        THEN it returns 404."""
        response = await async_client.get(
            f"/api/v1/coloquios/{uuid.uuid4()}",
        )
        assert response.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_fecha_academica_404(self, async_client):
        """GIVEN a non-existent fecha_academica ID
        WHEN GET /api/v1/coloquios/fechas-academicas/{id}
        THEN it returns 404."""
        response = await async_client.get(
            f"/api/v1/coloquios/fechas-academicas/{uuid.uuid4()}",
        )
        assert response.status_code == 404

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_post_coloquios_resultados_returns_403_without_permission(
        self, async_client,
    ):
        """GIVEN a client without calificaciones:importar
        WHEN POST /api/v1/coloquios/{id}/resultados
        THEN it returns 403."""
        response = await async_client.post(
            f"/api/v1/coloquios/{uuid.uuid4()}/resultados",
            json={"items": [{"alumno_id": str(uuid.uuid4()), "nota_final": "8"}]},
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_coloquios_fechas_academicas_returns_403_without_permission(
        self, async_client,
    ):
        """GIVEN a client without estructura:gestionar
        WHEN DELETE /api/v1/coloquios/fechas-academicas/{id}
        THEN it returns 403."""
        response = await async_client.delete(
            f"/api/v1/coloquios/fechas-academicas/{uuid.uuid4()}",
        )
        assert response.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_patch_fechas_academicas_returns_403_without_permission(
        self, async_client,
    ):
        """GIVEN a client without estructura:gestionar
        WHEN PATCH /api/v1/coloquios/fechas-academicas/{id}
        THEN it returns 403."""
        response = await async_client.patch(
            f"/api/v1/coloquios/fechas-academicas/{uuid.uuid4()}",
            json={"titulo": "Updated"},
        )
        assert response.status_code == 403
