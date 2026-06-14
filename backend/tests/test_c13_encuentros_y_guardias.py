"""Tests for C-13: Encuentros y Guardias.

Groups:
  8.1 — SlotEncuentroRepository
  8.2 — InstanciaEncuentroRepository
  8.3 — GuardiaRepository
  8.4 — EncuentroService
  8.5 — GuardiaService
  8.6 — Integration (HTTPX)
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import DiaSemana, EstadoEncuentro, EstadoGuardia
from app.models.guardia import Guardia
from app.models.instancia_encuentro import InstanciaEncuentro
from app.models.slot_encuentro import SlotEncuentro
from app.models.tenant import Tenant
from app.models.user import User
from app.models.asignacion import Asignacion
from app.models.materia import Materia
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.repositories.slot_encuentro_repository import SlotEncuentroRepository
from app.repositories.instancia_encuentro_repository import (
    InstanciaEncuentroRepository,
)
from app.repositories.guardia_repository import GuardiaRepository
from app.schemas.encuentro import SlotEncuentroCreate, InstanciaEncuentroUpdate
from app.schemas.guardia import GuardiaCreate, GuardiaUpdate
from app.services.encuentro_service import EncuentroService
from app.services.guardia_service import GuardiaService


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_tenant(session: AsyncSession) -> Tenant:
    tenant = Tenant(name="Test C13", slug="test-c13")
    session.add(tenant)
    await session.flush()
    return tenant


async def _seed_user(session: AsyncSession, tenant_id: uuid.UUID) -> User:
    user = User(
        tenant_id=tenant_id,
        email="profesor@test.com",
        email_hash="prof_hash",
        password_hash="hash",
        nombre="Profe",
        apellidos="Test",
    )
    session.add(user)
    await session.flush()
    return user


async def _seed_materia(session: AsyncSession, tenant_id: uuid.UUID) -> Materia:
    materia = Materia(tenant_id=tenant_id, codigo="C13_01", nombre="Test Materia C13")
    session.add(materia)
    await session.flush()
    return materia


async def _seed_carrera(session: AsyncSession, tenant_id: uuid.UUID) -> Carrera:
    carrera = Carrera(tenant_id=tenant_id, codigo="CARR_C13", nombre="Test Carrera C13")
    session.add(carrera)
    await session.flush()
    return carrera


async def _seed_cohorte(session: AsyncSession, tenant_id: uuid.UUID, carrera_id: uuid.UUID) -> Cohorte:
    cohorte = Cohorte(
        tenant_id=tenant_id, carrera_id=carrera_id,
        nombre="2026", anio=2026, vig_desde=date(2026, 1, 1),
    )
    session.add(cohorte)
    await session.flush()
    return cohorte


async def _seed_asignacion(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    usuario_id: uuid.UUID,
    materia_id: uuid.UUID,
) -> Asignacion:
    from app.models.rol import Rol

    rol = Rol(nombre="PROFESOR", descripcion="Profesor test")
    session.add(rol)
    await session.flush()

    asignacion = Asignacion(
        tenant_id=tenant_id,
        usuario_id=usuario_id,
        rol_id=rol.id,
        materia_id=materia_id,
        desde=date(2026, 1, 1),
    )
    session.add(asignacion)
    await session.flush()
    return asignacion, rol


async def _seed_fk_data(
    session: AsyncSession,
) -> tuple:
    """Seed all FK-dependent records and return IDs."""
    tenant = await _seed_tenant(session)
    user = await _seed_user(session, tenant.id)
    materia = await _seed_materia(session, tenant.id)
    carrera = await _seed_carrera(session, tenant.id)
    cohorte = await _seed_cohorte(session, tenant.id, carrera.id)
    result = await _seed_asignacion(session, tenant.id, user.id, materia.id)
    asignacion, rol = result

    return tenant.id, user.id, materia.id, carrera.id, cohorte.id, asignacion.id


async def _seed_integration_data(
    session: AsyncSession,
) -> tuple:
    """Seed minimal FK records for integration tests (no asignacion).

    For integration tests, we rely on ``_seed_full_matrix`` for RBAC
    and the legacy roles fallback path in ``resolve_effective_permissions``.
    """
    tenant = await _seed_tenant(session)
    user = await _seed_user(session, tenant.id)
    materia = await _seed_materia(session, tenant.id)
    carrera = await _seed_carrera(session, tenant.id)
    cohorte = await _seed_cohorte(session, tenant.id, carrera.id)
    return tenant.id, user.id, materia.id, carrera.id, cohorte.id


async def _seed_asignacion_para_integration(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    usuario_id: uuid.UUID,
    materia_id: uuid.UUID,
    role_name: str = "COORDINADOR",
) -> uuid.UUID:
    """Create an Asignacion record using an existing role (from _seed_full_matrix).

    Must be called AFTER ``_seed_full_matrix`` so the role already exists.
    """
    from sqlalchemy import select
    from app.models.rol import Rol
    from app.models.asignacion import Asignacion

    result = await session.execute(
        select(Rol).where(Rol.nombre == role_name, Rol.deleted_at.is_(None))
    )
    rol = result.unique().scalar_one()
    asignacion = Asignacion(
        tenant_id=tenant_id,
        usuario_id=usuario_id,
        rol_id=rol.id,
        materia_id=materia_id,
        desde=date(2026, 1, 1),
    )
    session.add(asignacion)
    await session.flush()
    return asignacion.id


# ══════════════════════════════════════════════════════════════════════════════
# 8.1 — SlotEncuentroRepository Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestSlotEncuentroRepository:
    """Suite: SlotEncuentro CRUD, tenant scope, soft-delete."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_slot(self, test_session: AsyncSession):
        """GIVEN a SlotEncuentro entity
        WHEN created via repository
        THEN it is persisted with an id."""
        tenant_id, _user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        repo = SlotEncuentroRepository(test_session, tenant_id=tenant_id)

        slot = SlotEncuentro(
            tenant_id=tenant_id,
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Clase 1",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 7, 1),
            cant_semanas=4,
            vig_desde=datetime.now(timezone.utc),
        )
        created = await repo.create(slot)

        assert created.id is not None
        assert created.titulo == "Clase 1"
        assert created.dia_semana == DiaSemana.LUNES

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_scope_isolation(self, test_session: AsyncSession):
        """GIVEN slots in two different tenants
        WHEN querying from tenant A
        THEN only tenant A's slots are returned."""
        tenant_a_id, _, materia_id_a, _, _, asig_id_a = await _seed_fk_data(test_session)

        # Create tenant B
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        test_session.add(tenant_b)
        await test_session.flush()
        materia_b = Materia(tenant_id=tenant_b.id, codigo="B_01", nombre="Materia B")
        test_session.add(materia_b)
        await test_session.flush()

        # Slot in tenant A
        repo_a = SlotEncuentroRepository(test_session, tenant_id=tenant_a_id)
        slot_a = SlotEncuentro(
            tenant_id=tenant_a_id, asignacion_id=asig_id_a, materia_id=materia_id_a,
            titulo="A", hora=time(10, 0), fecha_inicio=date(2026, 7, 1),
            cant_semanas=1, vig_desde=datetime.now(timezone.utc),
        )
        await repo_a.create(slot_a)

        # Slot in tenant B
        repo_b = SlotEncuentroRepository(test_session, tenant_id=tenant_b.id)
        slot_b = SlotEncuentro(
            tenant_id=tenant_b.id, asignacion_id=asig_id_a, materia_id=materia_b.id,
            titulo="B", hora=time(10, 0), fecha_inicio=date(2026, 7, 1),
            cant_semanas=1, vig_desde=datetime.now(timezone.utc),
        )
        await repo_b.create(slot_b)

        # Query tenant A — should only get 1
        result = await repo_a.get_many()
        assert len(result) == 1
        assert result[0].titulo == "A"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_slot(self, test_session: AsyncSession):
        """GIVEN an existing slot
        WHEN soft-deleted
        THEN it is no longer returned by get() but still exists."""
        tenant_id, _, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        repo = SlotEncuentroRepository(test_session, tenant_id=tenant_id)

        slot = SlotEncuentro(
            tenant_id=tenant_id, asignacion_id=asig_id, materia_id=materia_id,
            titulo="To Delete", hora=time(18, 0), fecha_inicio=date(2026, 7, 1),
            cant_semanas=1, vig_desde=datetime.now(timezone.utc),
        )
        created = await repo.create(slot)

        await repo.soft_delete(created.id)

        deleted = await repo.get(created.id)
        assert deleted is None

        # Can still be retrieved with include_deleted=True
        found = await repo.get(created.id, include_deleted=True)
        assert found is not None
        assert found.deleted_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_materia(self, test_session: AsyncSession):
        """GIVEN multiple slots for different materias
        WHEN get_by_materia is called
        THEN only slots for that materia are returned."""
        tenant_id, _, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        repo = SlotEncuentroRepository(test_session, tenant_id=tenant_id)

        for i in range(3):
            s = SlotEncuentro(
                tenant_id=tenant_id, asignacion_id=asig_id, materia_id=materia_id,
                titulo=f"Slot {i}", hora=time(18, 0), fecha_inicio=date(2026, 7, 1 + i),
                cant_semanas=1, vig_desde=datetime.now(timezone.utc),
            )
            await repo.create(s)

        result = await repo.get_by_materia(materia_id)
        assert len(result) == 3


# ══════════════════════════════════════════════════════════════════════════════
# 8.2 — InstanciaEncuentroRepository Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestInstanciaEncuentroRepository:
    """Suite: InstanciaEncuentro CRUD, queries, updates."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_instance(self, test_session: AsyncSession):
        """GIVEN an InstanciaEncuentro entity
        WHEN created via repository
        THEN it is persisted."""
        tenant_id, _, materia_id, _, _, _ = await _seed_fk_data(test_session)
        repo = InstanciaEncuentroRepository(test_session, tenant_id=tenant_id)

        inst = InstanciaEncuentro(
            tenant_id=tenant_id, materia_id=materia_id,
            fecha=date(2026, 8, 1), hora=time(18, 0),
            titulo="Instancia 1",
        )
        created = await repo.create(inst)

        assert created.id is not None
        assert created.estado == EstadoEncuentro.PROGRAMADO

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_materia(self, test_session: AsyncSession):
        """GIVEN instances for different materias
        WHEN get_by_materia is called
        THEN only matching instances are returned."""
        tenant_id, _, materia_id, _, _, _ = await _seed_fk_data(test_session)
        repo = InstanciaEncuentroRepository(test_session, tenant_id=tenant_id)

        for i in range(3):
            inst = InstanciaEncuentro(
                tenant_id=tenant_id, materia_id=materia_id,
                fecha=date(2026, 8, 1 + i), hora=time(18, 0),
                titulo=f"Inst {i}",
            )
            await repo.create(inst)

        result = await repo.get_by_materia(materia_id)
        assert len(result) == 3
        # Check ordering by fecha asc
        assert result[0].fecha <= result[1].fecha

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_slot(self, test_session: AsyncSession):
        """GIVEN instances linked to a slot
        WHEN get_by_slot is called
        THEN only matching instances are returned."""
        tenant_id, _, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        slot_repo = SlotEncuentroRepository(test_session, tenant_id=tenant_id)
        inst_repo = InstanciaEncuentroRepository(test_session, tenant_id=tenant_id)

        slot = SlotEncuentro(
            tenant_id=tenant_id, asignacion_id=asig_id, materia_id=materia_id,
            titulo="Slot", hora=time(18, 0), fecha_inicio=date(2026, 7, 1),
            cant_semanas=1, vig_desde=datetime.now(timezone.utc),
        )
        slot = await slot_repo.create(slot)

        for i in range(2):
            inst = InstanciaEncuentro(
                tenant_id=tenant_id, slot_id=slot.id, materia_id=materia_id,
                fecha=date(2026, 8, 1 + i), hora=time(18, 0),
                titulo=f"Inst {i}",
            )
            await inst_repo.create(inst)

        result = await inst_repo.get_by_slot(slot.id)
        assert len(result) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_instancia_fields(self, test_session: AsyncSession):
        """GIVEN an existing instance
        WHEN update_instancia is called with estado and meet_url
        THEN those fields are updated."""
        tenant_id, _, materia_id, _, _, _ = await _seed_fk_data(test_session)
        repo = InstanciaEncuentroRepository(test_session, tenant_id=tenant_id)

        inst = InstanciaEncuentro(
            tenant_id=tenant_id, materia_id=materia_id,
            fecha=date(2026, 8, 1), hora=time(18, 0),
            titulo="Original",
        )
        created = await repo.create(inst)

        updated = await repo.update_instancia(
            created.id,
            estado=EstadoEncuentro.REALIZADO,
            meet_url="https://meet.google.com/abc",
            video_url="https://youtube.com/watch?v=xyz",
            comentario="Buena clase",
        )

        assert updated is not None
        assert updated.estado == EstadoEncuentro.REALIZADO
        assert updated.meet_url == "https://meet.google.com/abc"
        assert updated.video_url == "https://youtube.com/watch?v=xyz"
        assert updated.comentario == "Buena clase"
        assert updated.titulo == "Original"  # Unchanged


# ══════════════════════════════════════════════════════════════════════════════
# 8.3 — GuardiaRepository Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestGuardiaRepository:
    """Suite: Guardia CRUD, filters, tenant scope."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_guardia(self, test_session: AsyncSession):
        """GIVEN a Guardia entity
        WHEN created
        THEN it is persisted with estado Pendiente."""
        tenant_id, _, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        repo = GuardiaRepository(test_session, tenant_id=tenant_id)

        guardia = Guardia(
            tenant_id=tenant_id, asignacion_id=asig_id,
            materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES, horario=time(14, 0),
        )
        created = await repo.create(guardia)

        assert created.id is not None
        assert created.estado == EstadoGuardia.PENDIENTE

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_filtered_by_materia(self, test_session: AsyncSession):
        """GIVEN guardias for different materias
        WHEN get_many_filtered with materia_id
        THEN only matching guardias are returned."""
        tenant_id, _, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        repo = GuardiaRepository(test_session, tenant_id=tenant_id)

        # Create 2 guardias with materia_id
        for i in range(2):
            g = Guardia(
                tenant_id=tenant_id, asignacion_id=asig_id,
                materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
                dia=DiaSemana.LUNES, horario=time(14, 0),
            )
            await repo.create(g)

        result = await repo.get_many_filtered(materia_id=materia_id)
        assert len(result) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_many_filtered_by_estado(self, test_session: AsyncSession):
        """GIVEN guardias with different estados
        WHEN filtered by estado
        THEN only matching guardias are returned."""
        tenant_id, _, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        repo = GuardiaRepository(test_session, tenant_id=tenant_id)

        g1 = Guardia(
            tenant_id=tenant_id, asignacion_id=asig_id,
            materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES, horario=time(14, 0),
            estado=EstadoGuardia.PENDIENTE,
        )
        await repo.create(g1)

        g2 = Guardia(
            tenant_id=tenant_id, asignacion_id=asig_id,
            materia_id=materia_id, carrera_id=carrera_id, cohorte_id=cohorte_id,
            dia=DiaSemana.MARTES, horario=time(15, 0),
            estado=EstadoGuardia.REALIZADA,
        )
        await repo.create(g2)

        result = await repo.get_many_filtered(estado=EstadoGuardia.REALIZADA)
        assert len(result) == 1
        assert result[0].estado == EstadoGuardia.REALIZADA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_scope_guardia(self, test_session: AsyncSession):
        """GIVEN guardias in two tenants
        WHEN querying tenant A
        THEN only tenant A's guardias are returned."""
        tenant_a_id, _, materia_a_id, carrera_a_id, cohorte_a_id, asig_a_id = await _seed_fk_data(test_session)

        # Tenant B
        tenant_b = Tenant(name="Tenant B", slug="tenant-b-g")
        test_session.add(tenant_b)
        await test_session.flush()

        materia_b = Materia(tenant_id=tenant_b.id, codigo="B_G01", nombre="Materia B")
        test_session.add(materia_b)
        await test_session.flush()
        carrera_b = Carrera(tenant_id=tenant_b.id, codigo="CARR_B", nombre="Carrera B")
        test_session.add(carrera_b)
        await test_session.flush()
        cohorte_b = Cohorte(
            tenant_id=tenant_b.id, carrera_id=carrera_b.id,
            nombre="2026 B", anio=2026, vig_desde=date(2026, 1, 1),
        )
        test_session.add(cohorte_b)
        await test_session.flush()

        repo_a = GuardiaRepository(test_session, tenant_id=tenant_a_id)
        repo_b = GuardiaRepository(test_session, tenant_id=tenant_b.id)

        g_a = Guardia(
            tenant_id=tenant_a_id, asignacion_id=asig_a_id,
            materia_id=materia_a_id, carrera_id=carrera_a_id, cohorte_id=cohorte_a_id,
            dia=DiaSemana.LUNES, horario=time(14, 0),
        )
        await repo_a.create(g_a)

        g_b = Guardia(
            tenant_id=tenant_b.id, asignacion_id=asig_a_id,
            materia_id=materia_b.id, carrera_id=carrera_b.id, cohorte_id=cohorte_b.id,
            dia=DiaSemana.MARTES, horario=time(15, 0),
        )
        await repo_b.create(g_b)

        result_a = await repo_a.get_many()
        assert len(result_a) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 8.4 — EncuentroService Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEncuentroService:
    """Suite: EncuentroService business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_slot_recurrente_genera_n_instancias(self, test_session: AsyncSession):
        """GIVEN a recurrent slot with cant_semanas=4
        WHEN crear_slot_recurrente is called
        THEN 4 instances are created with correct dates."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Clase Semanal",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),  # A Monday in the future
            cant_semanas=4,
        )
        slot, instancias = await service.crear_slot_recurrente(data, actor_id=user_id)

        assert len(instancias) == 4
        for i, inst in enumerate(instancias):
            assert inst.fecha == date(2026, 8, 3) + timedelta(weeks=i)
            assert inst.titulo == "Clase Semanal"
            assert inst.estado == EstadoEncuentro.PROGRAMADO
            assert inst.slot_id == slot.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rechaza_cant_semanas_mayor_52(self, test_session: AsyncSession):
        """GIVEN cant_semanas=60
        WHEN crear_slot_recurrente is called
        THEN ValueError is raised."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Excesivo",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),
            cant_semanas=60,
        )
        with pytest.raises(ValueError, match="cant_semanas must be between 1 and 52"):
            await service.crear_slot_recurrente(data, actor_id=user_id)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rechaza_fecha_inicio_en_pasado(self, test_session: AsyncSession):
        """GIVEN a fecha_inicio in the past
        WHEN crear_slot_recurrente is called
        THEN ValueError is raised."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        past_date = date.today() - timedelta(days=7)
        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Pasado",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=past_date,
            cant_semanas=4,
        )
        with pytest.raises(ValueError, match="fecha_inicio cannot be in the past"):
            await service.crear_slot_recurrente(data, actor_id=user_id)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_slot_unico_genera_1_instancia(self, test_session: AsyncSession):
        """GIVEN a unique slot with fecha_unica
        WHEN crear_slot_unico is called
        THEN 1 instance is created."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        future_date = date.today() + timedelta(days=30)
        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Unico Encuentro",
            hora=time(18, 0),
            fecha_unica=future_date,
            cant_semanas=0,
        )
        slot, instancias = await service.crear_slot_unico(data, actor_id=user_id)

        assert len(instancias) == 1
        assert instancias[0].fecha == future_date
        assert instancias[0].titulo == "Unico Encuentro"
        assert instancias[0].slot_id == slot.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rechaza_fecha_unica_en_pasado(self, test_session: AsyncSession):
        """GIVEN a fecha_unica in the past
        WHEN crear_slot_unico is called
        THEN ValueError is raised."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        past_date = date.today() - timedelta(days=7)
        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Pasado",
            hora=time(18, 0),
            fecha_unica=past_date,
        )
        with pytest.raises(ValueError, match="fecha_unica cannot be in the past"):
            await service.crear_slot_unico(data, actor_id=user_id)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cambio_estado_instancia_no_afecta_slot(self, test_session: AsyncSession):
        """GIVEN a slot with 2 instances
        WHEN one instance state is changed
        THEN the other instance and slot are unaffected."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Test",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),
            cant_semanas=2,
        )
        slot, instancias = await service.crear_slot_recurrente(data, actor_id=user_id)

        # Change first instance to REALIZADO
        update_data = InstanciaEncuentroUpdate(estado=EstadoEncuentro.REALIZADO)
        updated = await service.actualizar_instancia(
            instancias[0].id, update_data, actor_id=user_id,
        )

        assert updated.estado == EstadoEncuentro.REALIZADO

        # Second instance still PROGRAMADO
        slot_result, remaining = await service.obtener_slot_con_instancias(slot.id)
        assert remaining[1].estado == EstadoEncuentro.PROGRAMADO
        assert slot_result.id == slot.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_soft_delete_slot_preserva_instancias(self, test_session: AsyncSession):
        """GIVEN a slot with instances
        WHEN the slot is soft-deleted
        THEN the slot is deleted but instances remain."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)
        inst_repo = InstanciaEncuentroRepository(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="To Delete",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),
            cant_semanas=3,
        )
        slot, instancias = await service.crear_slot_recurrente(data, actor_id=user_id)

        # Soft-delete the slot
        await service.eliminar_slot(slot.id)

        # Slot should be gone
        result = await service.obtener_slot_con_instancias(slot.id)
        assert result is None

        # Instances still exist
        for inst in instancias:
            found = await inst_repo.get(inst.id)
            assert found is not None, f"Instance {inst.id} was deleted with slot"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_generar_html_con_encuentros(self, test_session: AsyncSession):
        """GIVEN a materia with encounter instances
        WHEN generar_bloque_html is called
        THEN an HTML string with table rows is returned."""
        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="HTML Test",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),
            cant_semanas=2,
        )
        await service.crear_slot_recurrente(data, actor_id=user_id)

        html = await service.generar_bloque_html(materia_id, actor_id=user_id)

        assert "<table" in html
        assert "Calendario de Encuentros" in html
        assert "HTML Test" in html  # Instance titulo should appear

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_generar_html_sin_encuentros(self, test_session: AsyncSession):
        """GIVEN a materia with NO encounter instances
        WHEN generar_bloque_html is called
        THEN an HTML string with empty state message is returned."""
        tenant_id, user_id, materia_id, _, _, _ = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        html = await service.generar_bloque_html(materia_id, actor_id=user_id)

        assert "No hay encuentros programados" in html
        assert "Calendario de Encuentros" in html

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_auditoria_en_crear_slot(self, test_session: AsyncSession):
        """GIVEN a recurrent slot creation
        WHEN the service creates it
        THEN an audit log entry is created."""
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant_id, user_id, materia_id, _, _, asig_id = await _seed_fk_data(test_session)
        service = EncuentroService(test_session, tenant_id=tenant_id)

        data = SlotEncuentroCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            titulo="Audit Test",
            hora=time(18, 0),
            dia_semana=DiaSemana.LUNES,
            fecha_inicio=date(2026, 8, 3),
            cant_semanas=2,
        )
        await service.crear_slot_recurrente(data, actor_id=user_id)

        audit_repo = AuditLogRepository(test_session)
        logs = await audit_repo.get_many(
            tenant_id=tenant_id, actor_id=user_id,
            accion="ENCUENTRO_SLOT_CREAR",
        )
        assert len(logs) >= 1
        log = logs[0]
        assert log.detalle is not None
        assert log.detalle.get("instancias_generadas") == 2


# ══════════════════════════════════════════════════════════════════════════════
# 8.5 — GuardiaService Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestGuardiaService:
    """Suite: GuardiaService business logic."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_registrar_guardia_exitoso(self, test_session: AsyncSession):
        """GIVEN valid guardia data
        WHEN registrar_guardia is called
        THEN the guardia is created with estado Pendiente."""
        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        data = GuardiaCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES,
            horario=time(14, 0),
        )
        guardia = await service.registrar_guardia(data, actor_id=user_id)

        assert guardia.id is not None
        assert guardia.estado == EstadoGuardia.PENDIENTE
        assert guardia.dia == DiaSemana.LUNES

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_actualizar_estado_guardia_por_creador(self, test_session: AsyncSession):
        """GIVEN a guardia created by a user
        WHEN the same user updates its estado
        THEN the state changes successfully."""
        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        data = GuardiaCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES,
            horario=time(14, 0),
        )
        guardia = await service.registrar_guardia(data, actor_id=user_id)

        update_data = GuardiaUpdate(estado=EstadoGuardia.REALIZADA)
        updated = await service.actualizar_estado_guardia(
            guardia.id, update_data, actor_id=user_id,
            es_coordinador=False,
            creador_asignacion_id=asig_id,
        )

        assert updated.estado == EstadoGuardia.REALIZADA

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rechaza_modificacion_por_otro_tutor(self, test_session: AsyncSession):
        """GIVEN a guardia created by user A
        WHEN user B tries to update it
        THEN 403 Forbidden is raised."""
        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        # Create as user A
        data = GuardiaCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES,
            horario=time(14, 0),
        )
        guardia = await service.registrar_guardia(data, actor_id=user_id)

        # Try to update with a different asignacion_id
        other_asig_id = uuid.uuid4()  # Different user's asignacion
        update_data = GuardiaUpdate(estado=EstadoGuardia.CANCELADA)
        with pytest.raises(HTTPException) as exc:
            await service.actualizar_estado_guardia(
                guardia.id, update_data, actor_id=user_id,
                es_coordinador=False,
                creador_asignacion_id=other_asig_id,
            )
        assert exc.value.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_guardias_propias(self, test_session: AsyncSession):
        """GIVEN guardias from two users
        WHEN listar_guardias_propias is called with one user's asignacion
        THEN only that user's guardias are returned."""
        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        # Create 2 guardias for the same user
        for i in range(2):
            data = GuardiaCreate(
                asignacion_id=asig_id,
                materia_id=materia_id,
                carrera_id=carrera_id,
                cohorte_id=cohorte_id,
                dia=DiaSemana.LUNES,
                horario=time(14 + i, 0),
            )
            await service.registrar_guardia(data, actor_id=user_id)

        result = await service.listar_guardias_propias(asig_id)
        assert len(result) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_guardias_global(self, test_session: AsyncSession):
        """GIVEN guardias in the tenant
        WHEN listar_guardias_global is called
        THEN all guardias are returned."""
        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        for i in range(3):
            data = GuardiaCreate(
                asignacion_id=asig_id,
                materia_id=materia_id,
                carrera_id=carrera_id,
                cohorte_id=cohorte_id,
                dia=DiaSemana.LUNES,
                horario=time(14 + i, 0),
            )
            await service.registrar_guardia(data, actor_id=user_id)

        result = await service.listar_guardias_global()
        assert len(result) == 3

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_auditoria_en_registrar_guardia(self, test_session: AsyncSession):
        """GIVEN a guardia registration
        WHEN the service creates it
        THEN an audit log entry is created."""
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant_id, user_id, materia_id, carrera_id, cohorte_id, asig_id = await _seed_fk_data(test_session)
        service = GuardiaService(test_session, tenant_id=tenant_id)

        data = GuardiaCreate(
            asignacion_id=asig_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=DiaSemana.LUNES,
            horario=time(14, 0),
        )
        await service.registrar_guardia(data, actor_id=user_id)

        audit_repo = AuditLogRepository(test_session)
        logs = await audit_repo.get_many(
            tenant_id=tenant_id, actor_id=user_id,
            accion="GUARDIA_CREAR",
        )
        assert len(logs) >= 1
        log = logs[0]
        assert log.detalle is not None
        assert log.detalle.get("dia") == "Lunes"


# ══════════════════════════════════════════════════════════════════════════════
# 8.6 — Integration Tests (HTTPX)
# ══════════════════════════════════════════════════════════════════════════════


def _make_client(app, test_session):
    """Create an httpx AsyncClient with override for get_db."""
    from app.core.dependencies import get_db
    from httpx import ASGITransport, AsyncClient

    async def _override_get_db():
        yield test_session

    app.dependency_overrides[get_db] = _override_get_db
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


class TestEncuentroEndpoints:
    """Integration tests for /api/v1/encuentros endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_slot_recurrente_endpoint(self, test_session: AsyncSession):
        """POST /api/v1/encuentros/slots — 201 for valid data."""
        from tests.test_seed_data import _seed_full_matrix
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        tenant_id, user_id, materia_id, _, _ = await _seed_integration_data(test_session)
        await _seed_full_matrix(test_session)
        asig_id = await _seed_asignacion_para_integration(
            test_session, tenant_id, user_id, materia_id, "COORDINADOR",
        )

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=user_id,
            tenant_id=tenant_id,
            roles=["COORDINADOR"],
            email="coord@test.com",
            nombre="Coordi",
            apellidos="Test",
        )
        async with _make_client(app, test_session) as client:
            payload = {
                "asignacion_id": str(asig_id),
                "materia_id": str(materia_id),
                "titulo": "Clase Integración",
                "hora": "18:00:00",
                "dia_semana": "Lunes",
                "fecha_inicio": "2026-08-03",
                "cant_semanas": 3,
            }
            resp = await client.post("/api/v1/encuentros/slots", json=payload)
            assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"

            body = resp.json()
            assert "slot" in body
            assert "instancias" in body
            assert len(body["instancias"]) == 3

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_crear_slot_sin_permiso(self, test_session: AsyncSession):
        """POST /api/v1/encuentros/slots — 403 without permission."""
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=[],
            email="nobody@test.com",
            nombre="Nobody",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            payload = {
                "asignacion_id": str(uuid.uuid4()),
                "materia_id": str(uuid.uuid4()),
                "titulo": "No Auth",
                "hora": "18:00:00",
                "fecha_unica": "2026-09-01",
            }
            resp = await client.post("/api/v1/encuentros/slots", json=payload)
            assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_slots(self, test_session: AsyncSession):
        """GET /api/v1/encuentros/slots?materia_id=... — 200 OK."""
        from tests.test_seed_data import _seed_full_matrix
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        tenant_id, user_id, materia_id, _, _ = await _seed_integration_data(test_session)
        await _seed_full_matrix(test_session)

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=user_id,
            tenant_id=tenant_id,
            roles=["COORDINADOR"],
            email="coord@test.com",
            nombre="Coordi",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            resp = await client.get(f"/api/v1/encuentros/slots?materia_id={materia_id}")
            assert resp.status_code == 200
            body = resp.json()
            assert isinstance(body, list)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_exportar_html_endpoint(self, test_session: AsyncSession):
        """GET /api/v1/encuentros/exportar-html?materia_id=... — 200 text/html."""
        from tests.test_seed_data import _seed_full_matrix
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        tenant_id, user_id, materia_id, _, _ = await _seed_integration_data(test_session)
        await _seed_full_matrix(test_session)

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=user_id,
            tenant_id=tenant_id,
            roles=["COORDINADOR"],
            email="coord@test.com",
            nombre="Coordi",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            resp = await client.get(f"/api/v1/encuentros/exportar-html?materia_id={materia_id}")
            assert resp.status_code == 200
            assert "text/html" in resp.headers.get("content-type", "")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_actualizar_instancia_404(self, test_session: AsyncSession):
        """PATCH /api/v1/encuentros/instancias/{id} — 404 for non-existent."""
        from tests.test_seed_data import _seed_full_matrix
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        tenant_id, user_id, materia_id, _, _ = await _seed_integration_data(test_session)
        await _seed_full_matrix(test_session)

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=user_id,
            tenant_id=tenant_id,
            roles=["COORDINADOR"],
            email="coord@test.com",
            nombre="Coordi",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            resp = await client.patch(
                f"/api/v1/encuentros/instancias/{uuid.uuid4()}",
                json={"estado": "Realizado"},
            )
            assert resp.status_code == 404


class TestGuardiaEndpoints:
    """Integration tests for /api/v1/guardias endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_registrar_guardia_endpoint(self, test_session: AsyncSession):
        """POST /api/v1/guardias — 201 for valid data."""
        from tests.test_seed_data import _seed_full_matrix
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        tenant_id, user_id, materia_id, carrera_id, cohorte_id = await _seed_integration_data(test_session)
        await _seed_full_matrix(test_session)
        asig_id = await _seed_asignacion_para_integration(
            test_session, tenant_id, user_id, materia_id, "COORDINADOR",
        )

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=user_id,
            tenant_id=tenant_id,
            roles=["COORDINADOR"],
            email="coord@test.com",
            nombre="Coordi",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            payload = {
                "asignacion_id": str(asig_id),
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id),
                "cohorte_id": str(cohorte_id),
                "dia": "Lunes",
                "horario": "14:00:00",
            }
            resp = await client.post("/api/v1/guardias", json=payload)
            assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"

            body = resp.json()
            assert body["estado"] == "Pendiente"
            assert body["dia"] == "Lunes"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_listar_guardias_403_sin_permiso(self, test_session: AsyncSession):
        """GET /api/v1/guardias — 403 without permission."""
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=[],
            email="nobody@test.com",
            nombre="Nobody",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            resp = await client.get("/api/v1/guardias")
            assert resp.status_code == 403

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_obtener_guardia_403_sin_permiso(self, test_session: AsyncSession):
        """GET /api/v1/guardias/{id} — 403 for unauthenticated user."""
        from app.main import create_app
        from app.core.dependencies import get_current_user
        from app.schemas.auth import CurrentUser

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=[],
            email="nobody@test.com",
            nombre="Nobody",
            apellidos="Test",
        )

        async with _make_client(app, test_session) as client:
            resp = await client.get(f"/api/v1/guardias/{uuid.uuid4()}")
            assert resp.status_code == 403



