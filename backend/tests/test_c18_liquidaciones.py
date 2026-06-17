"""Tests for C-18: Liquidaciones y Honorarios — backend module.

Groups:
  10.1 — Enum tests
  10.2 — Pure calculation tests (calculo_liquidacion.py)
  10.3 — LiquidacionService.calcular_preview
  10.4 — LiquidacionService.calcular_y_persistir
  10.5 — LiquidacionService.cerrar
  10.6 — Facturante exclusion (RN-35)
  10.7 — NEXO separation (RN-36)
  10.8 — KPI aggregation
  10.9 — FacturaService CRUD + estado transition
  10.10 — Factura creation for non-facturador (400)
  10.11 — SalarioService CRUD + audit
  10.12 — Permission guards (403)
  10.13 — Tenant isolation
  10.14 — CSV export
  10.15 — Materia grupo_plus via API
  10.16 — Migration test
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base
from app.models.asignacion import Asignacion
from app.models.cohorte import Cohorte
from app.models.carrera import Carrera
from app.models.enums import EstadoFactura, EstadoLiquidacion
from app.models.factura import Factura
from app.models.liquidacion import Liquidacion
from app.models.materia import Materia
from app.models.permiso import Permiso
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso
from app.models.salario_base import SalarioBase
from app.models.salario_plus import SalarioPlus
from app.models.tenant import Tenant
from app.models.user import User
from sqlalchemy import select as _select

from app.schemas.auth import CurrentUser
from app.services.calculo_liquidacion import (
    ComisionData,
    DocenteInput,
    MateriaGrupoInput,
    SalarioBaseInput,
    SalarioPlusInput,
    calcular_liquidacion_docente,
    calcular_preview_completo,
)


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════

TENANT_A = uuid.uuid4()
TENANT_B = uuid.uuid4()


def _make_user(
    roles: list[str] | None = None,
    user_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
) -> CurrentUser:
    """Create a CurrentUser for testing."""
    return CurrentUser(
        id=user_id or uuid.uuid4(),
        tenant_id=tenant_id or TENANT_A,
        roles=roles or ["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


async def _seed_salary_grid(session: AsyncSession, tenant_id: uuid.UUID) -> dict:
    """Seed salary grid data for tests.

    Creates:
    - One SalarioBase for PROFESOR: 1000
    - One SalarioBase for TUTOR: 500
    - One SalarioBase for NEXO: 500
    - One SalarioPlus for (LABORATORIO, PROFESOR): 200
    - One SalarioPlus for (TRABAJO_FINAL, PROFESOR): 150

    Returns dict with generated IDs.
    """
    base_prof = SalarioBase(
        tenant_id=tenant_id,
        rol="PROFESOR",
        monto=Decimal("1000"),
        desde=date(2026, 1, 1),
    )
    session.add(base_prof)
    base_tutor = SalarioBase(
        tenant_id=tenant_id,
        rol="TUTOR",
        monto=Decimal("500"),
        desde=date(2026, 1, 1),
    )
    session.add(base_tutor)
    base_nexo = SalarioBase(
        tenant_id=tenant_id,
        rol="NEXO",
        monto=Decimal("500"),
        desde=date(2026, 1, 1),
    )
    session.add(base_nexo)
    plus_lab = SalarioPlus(
        tenant_id=tenant_id,
        grupo="LABORATORIO",
        rol="PROFESOR",
        descripcion="Laboratorio",
        monto=Decimal("200"),
        desde=date(2026, 1, 1),
    )
    session.add(plus_lab)
    plus_tf = SalarioPlus(
        tenant_id=tenant_id,
        grupo="TRABAJO_FINAL",
        rol="PROFESOR",
        descripcion="Trabajo Final",
        monto=Decimal("150"),
        desde=date(2026, 1, 1),
    )
    session.add(plus_tf)
    await session.flush()
    return {
        "base_prof_id": base_prof.id,
        "base_tutor_id": base_tutor.id,
        "base_nexo_id": base_nexo.id,
        "plus_lab_id": plus_lab.id,
        "plus_tf_id": plus_tf.id,
    }


async def _seed_academic_structure(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    extra_materia_without_grupo: bool = False,
) -> dict:
    """Seed academic structure for liquidacion calculation tests.

    Creates tenant, carrera, cohorte, materias, users, asignaciones.

    Returns dict with all generated IDs.
    """
    # NOTE: flush Tenant before Carrera is intentional. SQLAlchemy 2.0.48
    # UoW fails to sort inserts by FK when the FK is defined via a mixin
    # (TenantScopedMixin) against Tenant (which is the root entity without
    # tenant_id). Without this explicit flush, Carrera's INSERT happens
    # before Tenant's, causing ForeignKeyViolation.
    tenant = Tenant(id=tenant_id, name="Test Tenant", slug=f"test-{tenant_id.hex[:8]}")
    session.add(tenant)
    await session.flush()

    carrera = Carrera(tenant_id=tenant_id, nombre="Test Carrera", codigo="TST")
    session.add(carrera)
    await session.flush()

    cohorte = Cohorte(
        tenant_id=tenant_id,
        nombre="2026",
        anio=2026,
        vig_desde=date(2026, 1, 1),
        carrera_id=carrera.id,
    )
    session.add(cohorte)
    await session.flush()

    # Roles (get-or-create: Rol is global, not tenant-scoped)
    role_names = {}
    for nombre, descripcion in [
        ("PROFESOR", "Professor"),
        ("TUTOR", "Tutor"),
        ("NEXO", "Nexo"),
        ("FINANZAS", "Finanzas"),
        ("ADMIN", "Administrator"),
    ]:
        existing = await session.execute(
            _select(Rol).where(Rol.nombre == nombre)
        )
        r = existing.unique().scalar_one_or_none()
        if r is None:
            r = Rol(nombre=nombre, descripcion=descripcion)
            session.add(r)
            await session.flush()
        role_names[nombre] = r

    profe_role = role_names["PROFESOR"]
    tutor_role = role_names["TUTOR"]
    nexo_role = role_names["NEXO"]
    finanzas_role = role_names["FINANZAS"]
    admin_role = role_names["ADMIN"]

    # Permissions (get-or-create: Permiso is global, not tenant-scoped)
    permiso_codes = [
        "liquidaciones:ver", "liquidaciones:calcular", "liquidaciones:cerrar",
        "liquidaciones:exportar", "liquidaciones:configurar-salarios",
        "liquidaciones:gestionar-facturas",
        "estructura:gestionar",
    ]
    for codigo in permiso_codes:
        existing = await session.execute(
            _select(Permiso).where(Permiso.codigo == codigo)
        )
        if existing.unique().scalar_one_or_none() is not None:
            continue
        modulo, accion = codigo.split(":", 1)
        p = Permiso(
            codigo=codigo,
            modulo=modulo,
            accion=accion,
            descripcion=codigo,
        )
        session.add(p)
    await session.flush()

    # Assign permissions to FINANZAS (skip if already assigned)
    all_permisos = await session.execute(_select(Permiso))
    for permiso in all_permisos.unique().scalars().all():
        rp_exists = await session.execute(
            _select(RolPermiso).where(
                RolPermiso.rol_id == finanzas_role.id,
                RolPermiso.permiso_id == permiso.id,
            )
        )
        if rp_exists.unique().scalar_one_or_none() is None:
            rp = RolPermiso(rol_id=finanzas_role.id, permiso_id=permiso.id, alcance="global")
            session.add(rp)

    # Also assign liquidaciones:ver to ADMIN (skip if already assigned)
    admin_perm = await session.execute(
        _select(Permiso).where(Permiso.codigo == "liquidaciones:ver")
    )
    admin_perm_obj = admin_perm.unique().scalar_one_or_none()
    if admin_perm_obj:
        rp_exists = await session.execute(
            _select(RolPermiso).where(
                RolPermiso.rol_id == admin_role.id,
                RolPermiso.permiso_id == admin_perm_obj.id,
            )
        )
        if rp_exists.unique().scalar_one_or_none() is None:
            rp = RolPermiso(rol_id=admin_role.id, permiso_id=admin_perm_obj.id, alcance="global")
            session.add(rp)
    await session.flush()

    # Materias
    materia_lab = Materia(
        tenant_id=tenant_id,
        codigo="LAB101",
        nombre="Laboratorio 101",
        grupo_plus="LABORATORIO",
    )
    session.add(materia_lab)
    materia_tf = Materia(
        tenant_id=tenant_id,
        codigo="TF101",
        nombre="Trabajo Final 101",
        grupo_plus="TRABAJO_FINAL",
    )
    session.add(materia_tf)

    if extra_materia_without_grupo:
        materia_no_grupo = Materia(
            tenant_id=tenant_id,
            codigo="TEORIA101",
            nombre="Teoría 101",
            grupo_plus=None,
        )
        session.add(materia_no_grupo)

    await session.flush()

    # Users
    profe_user = User(
        tenant_id=tenant_id,
        email="profe@test.com",
        email_hash="profe_hash",
        password_hash="dummy",
        nombre="Profesor",
        apellidos="Test",
        roles=["PROFESOR"],
        estado="ACTIVO",
        facturador=False,
    )
    session.add(profe_user)

    tutor_user = User(
        tenant_id=tenant_id,
        email="tutor@test.com",
        email_hash="tutor_hash",
        password_hash="dummy",
        nombre="Tutor",
        apellidos="Test",
        roles=["TUTOR"],
        estado="ACTIVO",
        facturador=False,
    )
    session.add(tutor_user)

    nexo_user = User(
        tenant_id=tenant_id,
        email="nexo@test.com",
        email_hash="nexo_hash",
        password_hash="dummy",
        nombre="Nexo",
        apellidos="Test",
        roles=["NEXO"],
        estado="ACTIVO",
        facturador=False,
    )
    session.add(nexo_user)

    facturante_user = User(
        tenant_id=tenant_id,
        email="fact@test.com",
        email_hash="fact_hash",
        password_hash="dummy",
        nombre="Facturante",
        apellidos="Test",
        roles=["PROFESOR"],
        estado="ACTIVO",
        facturador=True,
    )
    session.add(facturante_user)

    await session.flush()

    # Asignaciones (active in 2026-06)
    asignaciones = [
        Asignacion(
            tenant_id=tenant_id,
            usuario_id=profe_user.id,
            rol_id=profe_role.id,
            materia_id=materia_lab.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision A", "Comision B"],
        ),
        Asignacion(
            tenant_id=tenant_id,
            usuario_id=profe_user.id,
            rol_id=profe_role.id,
            materia_id=materia_tf.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision C"],
        ),
        Asignacion(
            tenant_id=tenant_id,
            usuario_id=tutor_user.id,
            rol_id=tutor_role.id,
            materia_id=materia_lab.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision A"],
        ),
        Asignacion(
            tenant_id=tenant_id,
            usuario_id=nexo_user.id,
            rol_id=nexo_role.id,
            materia_id=materia_lab.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision A"],
        ),
        Asignacion(
            tenant_id=tenant_id,
            usuario_id=facturante_user.id,
            rol_id=profe_role.id,
            materia_id=materia_lab.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision A"],
        ),
    ]
    for a in asignaciones:
        session.add(a)

    if extra_materia_without_grupo:
        session.add(Asignacion(
            tenant_id=tenant_id,
            usuario_id=profe_user.id,
            rol_id=profe_role.id,
            materia_id=materia_no_grupo.id,
            cohorte_id=cohorte.id,
            desde=date(2026, 1, 1),
            comisiones=["Comision Unica"],
        ))

    await session.flush()

    return {
        "tenant_id": tenant_id,
        "cohorte_id": cohorte.id,
        "carrera_id": carrera.id,
        "materia_lab_id": materia_lab.id,
        "materia_tf_id": materia_tf.id,
        "profe_user_id": profe_user.id,
        "tutor_user_id": tutor_user.id,
        "nexo_user_id": nexo_user.id,
        "facturante_user_id": facturante_user.id,
        "profe_role_id": profe_role.id,
        "tutor_role_id": tutor_role.id,
        "nexo_role_id": nexo_role.id,
        "finanzas_role_id": finanzas_role.id,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 10.1 — Enum tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoLiquidacion:
    """EstadoLiquidacion enum values and transitions."""

    def test_abierta_value(self):
        assert EstadoLiquidacion.ABIERTA.value == "Abierta"

    def test_cerrada_value(self):
        assert EstadoLiquidacion.CERRADA.value == "Cerrada"

    def test_enum_members(self):
        members = {e.value for e in EstadoLiquidacion}
        assert members == {"Abierta", "Cerrada"}


class TestEstadoFactura:
    """EstadoFactura enum values and transitions."""

    def test_pendiente_value(self):
        assert EstadoFactura.PENDIENTE.value == "Pendiente"

    def test_abonada_value(self):
        assert EstadoFactura.ABONADA.value == "Abonada"

    def test_enum_members(self):
        members = {e.value for e in EstadoFactura}
        assert members == {"Pendiente", "Abonada"}


# ══════════════════════════════════════════════════════════════════════════════
# 10.2 — Pure calculation tests (calculo_liquidacion.py)
# ══════════════════════════════════════════════════════════════════════════════


class TestCalculoLiquidacion:
    """Pure calculation logic — no database dependencies."""

    def test_base_plus_plus_equals_total(self):
        """RN-21: Total = Base + Σ(Plus × N_comisiones)."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = SalarioBaseInput(monto=Decimal("1000"))
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200"))],
        }
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.monto_base == Decimal("1000")
        assert result.monto_plus == Decimal("200")
        assert result.total == Decimal("1200")
        assert result.excluido_por_factura is False

    def test_multiple_comisiones_accumulate(self):
        """RN-33: Multiple comisiones of same group accumulate plus."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
                ComisionData(materia_id=uuid.uuid4()),
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        # All 3 comisiones map to same grupo_plus
        mid_a, mid_b, mid_c = (
            docente.comisiones[0].materia_id,
            docente.comisiones[1].materia_id,
            docente.comisiones[2].materia_id,
        )
        salario_base = SalarioBaseInput(monto=Decimal("1000"))
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200"))],
        }
        materias = {
            mid_a: MateriaGrupoInput(grupo_plus="LABORATORIO"),
            mid_b: MateriaGrupoInput(grupo_plus="LABORATORIO"),
            mid_c: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        # 3 comisiones × 200 = 600
        assert result.monto_plus == Decimal("600")
        assert result.total == Decimal("1600")

    def test_materia_without_grupo_plus_contributes_no_plus(self):
        """RN-34: Materia without grupo_plus contributes no plus."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = SalarioBaseInput(monto=Decimal("1000"))
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200"))],
        }
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus=None),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.monto_plus == Decimal("0")
        assert result.total == Decimal("1000")

    def test_no_vigente_salario_base(self):
        """No vigente SalarioBase → monto_base = 0."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = None  # No vigente base
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200"))],
        }
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.monto_base == Decimal("0")
        assert result.monto_plus == Decimal("200")
        assert result.total == Decimal("200")

    def test_no_vigente_salario_plus(self):
        """No vigente SalarioPlus → monto_plus = 0."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = SalarioBaseInput(monto=Decimal("1000"))
        plus_por_grupo = {}  # No plus records
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.monto_plus == Decimal("0")
        assert result.total == Decimal("1000")

    def test_facturante_exclusion(self):
        """RN-35: facturador=true → excluido_por_factura=true, total=0."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="PROFESOR",
            es_nexo=False,
            facturador=True,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = SalarioBaseInput(monto=Decimal("1000"))
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200"))],
        }
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.excluido_por_factura is True
        assert result.monto_base == Decimal("0")
        assert result.monto_plus == Decimal("0")
        assert result.total == Decimal("0")
        assert result.comisiones_detalle == []

    def test_nexo_not_excluded(self):
        """RN-36: NEXO role → es_nexo=true, still summed in total."""
        docente = DocenteInput(
            usuario_id=uuid.uuid4(),
            rol="NEXO",
            es_nexo=True,
            facturador=False,
            comisiones=[
                ComisionData(materia_id=uuid.uuid4()),
            ],
        )
        salario_base = SalarioBaseInput(monto=Decimal("500"))
        plus_por_grupo = {
            "LABORATORIO": [SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("100"))],
        }
        materias = {
            docente.comisiones[0].materia_id: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=salario_base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )

        assert result.es_nexo is True
        assert result.excluido_por_factura is False
        assert result.total == Decimal("600")

    def test_calcular_preview_completo_aggregates(self):
        """calcular_preview_completo aggregates KPIs correctly."""
        mid = uuid.uuid4()
        docentes = [
            DocenteInput(
                usuario_id=uuid.uuid4(),
                rol="PROFESOR",
                es_nexo=False,
                facturador=False,
                comisiones=[ComisionData(materia_id=mid)],
            ),
            DocenteInput(
                usuario_id=uuid.uuid4(),
                rol="PROFESOR",
                es_nexo=False,
                facturador=True,
                comisiones=[ComisionData(materia_id=mid)],
            ),
            DocenteInput(
                usuario_id=uuid.uuid4(),
                rol="NEXO",
                es_nexo=True,
                facturador=False,
                comisiones=[],
            ),
        ]
        salarios_base = {
            "PROFESOR": SalarioBaseInput(monto=Decimal("1000")),
            "NEXO": SalarioBaseInput(monto=Decimal("500")),
        }
        plus_por_grupo_rol = {
            ("LABORATORIO", "PROFESOR"): [
                SalarioPlusInput(grupo="LABORATORIO", monto=Decimal("200")),
            ],
        }
        materias = {
            mid: MateriaGrupoInput(grupo_plus="LABORATORIO"),
        }

        results, kpis = calcular_preview_completo(
            docentes=docentes,
            salarios_base=salarios_base,
            plus_por_grupo_rol=plus_por_grupo_rol,
            materias=materias,
        )

        assert kpis.cantidad_docentes == 3
        assert kpis.cantidad_nexos == 1
        assert kpis.cantidad_excluidos_por_factura == 1
        # Total sin factura: PROFESOR (1000+200=1200) + NEXO (500) = 1700
        assert kpis.total_sin_factura == Decimal("1700")
        # Total con factura: 0 (facturante excluded)
        assert kpis.total_con_factura == Decimal("0")
        # Verify individual results
        assert results[0].total == Decimal("1200")
        assert results[1].total == Decimal("0")
        assert results[1].excluido_por_factura is True
        assert results[2].total == Decimal("500")
        assert results[2].es_nexo is True


# ══════════════════════════════════════════════════════════════════════════════
# Helpers for service-level tests (10.3–10.11)
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_liquidacion_test_data(
    session: AsyncSession,
    tenant_id: uuid.UUID = TENANT_A,
) -> dict:
    """Comprehensive seed for liquidacion service tests.

    Creates:
    - Academic structure (tenant, carrera, cohorte, materias)
    - Users (PROFESOR, TUTOR, NEXO, facturante)
    - Salary grid (bases + plus)
    - Active asignaciones

    Returns dict with all IDs.
    """
    data = await _seed_academic_structure(session, tenant_id)
    grid = await _seed_salary_grid(session, tenant_id)
    data.update(grid)
    return data


# ══════════════════════════════════════════════════════════════════════════════
# 10.3 — LiquidacionService.calcular_preview
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestLiquidacionServicePreview:
    """LiquidacionService.calcular_preview() — returns calculated values
    without persisting."""

    async def test_preview_returns_items(self, test_session: AsyncSession):
        """GIVEN seeded academic data and salary grid
        WHEN calcular_preview is called
        THEN returns items and kpis without persisting."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        items, kpis = await service.calcular_preview(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        # Verify items
        assert len(items) > 0
        # Find the profesor (non-facturante)
        profe_item = next(
            (i for i in items if i["usuario_id"] == data["profe_user_id"]), None
        )
        assert profe_item is not None
        # Profesor has 3 comisiones: Lab (2 comisiones × 200) + TF (1 comision × 150)
        # Base = 1000, Plus = 2*200 + 150 = 550, Total = 1550
        assert profe_item["monto_base"] == 1000
        assert profe_item["monto_plus"] == 550
        assert profe_item["total"] == 1550

        # Verify facturante is excluded
        fact_item = next(
            (i for i in items if i["usuario_id"] == data["facturante_user_id"]), None
        )
        assert fact_item is not None
        assert fact_item["excluido_por_factura"] is True
        assert fact_item["total"] == 0

        # Verify KPIs
        assert kpis["cantidad_docentes"] == 4  # profe, tutor, nexo, facturante
        assert kpis["cantidad_nexos"] == 1
        assert kpis["cantidad_excluidos_por_factura"] == 1

        # Verify nothing persisted (no liquidacion records created)
        from sqlalchemy import select, func
        count_result = await test_session.execute(
            select(func.count(Liquidacion.id))
        )
        count = count_result.scalar() or 0
        assert count == 0

    async def test_preview_no_docentes_returns_empty(
        self, test_session: AsyncSession,
    ):
        """GIVEN no active asignaciones for the cohorte+periodo
        WHEN calcular_preview is called
        THEN returns empty items and zero KPIs."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        # Use a period before the seed's desde (2026-01-01), so no
        # asignaciones are active (they have desde=2026-01-01).
        items, kpis = await service.calcular_preview(
            cohorte_id=data["cohorte_id"],
            periodo="2025-12",
        )

        assert len(items) == 0
        assert kpis["cantidad_docentes"] == 0


# ══════════════════════════════════════════════════════════════════════════════
# 10.4 — LiquidacionService.calcular_y_persistir
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestLiquidacionServicePersist:
    """LiquidacionService.calcular_y_persistir() — creates Liquidacion records."""

    async def test_persist_creates_records(self, test_session: AsyncSession):
        """GIVEN seeded data
        WHEN calcular_y_persistir is called
        THEN Liquidacion records are created with estado=Abierta."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, kpis = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        assert len(created) == 4  # profe, tutor, nexo, facturante
        for liq in created:
            assert liq.estado == EstadoLiquidacion.ABIERTA
            assert liq.tenant_id == TENANT_A
            assert liq.periodo == "2026-06"

        # Verify they are actually persisted
        from sqlalchemy import select, func
        count_result = await test_session.execute(
            select(func.count(Liquidacion.id))
        )
        count = count_result.scalar() or 0
        assert count == 4

    async def test_persist_replaces_existing_abierta(
        self, test_session: AsyncSession,
    ):
        """GIVEN existing liquidaciones for the same cohorte+periodo
        WHEN calcular_y_persistir is called again
        THEN old records are soft-deleted and new ones created."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        # First calculation
        first_batch, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )
        first_ids = {liq.id for liq in first_batch}

        # Second calculation (should replace)
        second_batch, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )
        second_ids = {liq.id for liq in second_batch}

        # Should have new IDs (old ones were soft-deleted)
        assert first_ids.isdisjoint(second_ids)

        # Old records should have deleted_at set
        from sqlalchemy import select
        for old_id in first_ids:
            result = await test_session.execute(
                select(Liquidacion).where(Liquidacion.id == old_id)
            )
            old_liq = result.unique().scalar_one_or_none()
            assert old_liq is not None
            assert old_liq.deleted_at is not None


# ══════════════════════════════════════════════════════════════════════════════
# 10.5 — LiquidacionService.cerrar
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestLiquidacionServiceCerrar:
    """LiquidacionService.cerrar() — transition Abierta → Cerrada."""

    async def test_cerrar_transition(self, test_session: AsyncSession):
        """GIVEN a liquidacion in Abierta state
        WHEN cerrar is called
        THEN estado changes to Cerrada."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        liq_id = created[0].id
        closed = await service.cerrar(liq_id)

        assert closed.estado == EstadoLiquidacion.CERRADA
        assert closed.id == liq_id

    async def test_cerrar_already_closed_raises_error(
        self, test_session: AsyncSession,
    ):
        """GIVEN a liquidacion already in Cerrada state
        WHEN cerrar is called
        THEN ValueError is raised (409)."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        liq_id = created[0].id
        await service.cerrar(liq_id)

        with pytest.raises(ValueError, match="already CERRADA"):
            await service.cerrar(liq_id)

    async def test_cerrar_nonexistent_raises_error(
        self, test_session: AsyncSession,
    ):
        """GIVEN a non-existent liquidacion_id
        WHEN cerrar is called
        THEN ValueError is raised."""
        from app.services.liquidacion_service import LiquidacionService

        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=uuid.uuid4(),
        )

        with pytest.raises(ValueError, match="not found"):
            await service.cerrar(uuid.uuid4())

    async def test_cerrar_recalculates_with_closed_rejected(
        self, test_session: AsyncSession,
    ):
        """GIVEN a liquidacion that was closed
        WHEN calcular_y_persistir tries to recalculate the same cohorte+periodo
        THEN ValueError is raised because closed liquidacion blocks recalc."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        # Close ALL liquidaciones
        for liq in created:
            await service.cerrar(liq.id)

        # Trying to recalculate should fail
        with pytest.raises(ValueError, match="already CERRADA"):
            await service.calcular_y_persistir(
                cohorte_id=data["cohorte_id"],
                periodo="2026-06",
            )


# ══════════════════════════════════════════════════════════════════════════════
# 10.6 — Facturante exclusion (RN-35)
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestFacturanteExclusion:
    """RN-35: facturador=true → excluido_por_factura=true, total=0."""

    async def test_facturante_excluded_in_preview(self, test_session: AsyncSession):
        """GIVEN a facturante docente
        WHEN preview is calculated
        THEN that docente has excluido_por_factura=True and total=0."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        items, _ = await service.calcular_preview(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        fact_item = next(
            (i for i in items if i["usuario_id"] == data["facturante_user_id"]), None
        )
        assert fact_item is not None
        assert fact_item["excluido_por_factura"] is True
        assert fact_item["total"] == 0
        assert fact_item["monto_base"] == 0
        assert fact_item["monto_plus"] == 0

    async def test_facturante_excluded_in_persist(self, test_session: AsyncSession):
        """GIVEN a facturante docente
        WHEN persist is called
        THEN the created liquidacion has excluido_por_factura=True and total=0."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, _ = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        fact_liq = next(
            (liq for liq in created if liq.usuario_id == data["facturante_user_id"]), None
        )
        assert fact_liq is not None
        assert fact_liq.excluido_por_factura is True
        assert fact_liq.total == 0
        assert fact_liq.monto_base == 0
        assert fact_liq.monto_plus == 0


# ══════════════════════════════════════════════════════════════════════════════
# 10.7 — NEXO separation (RN-36)
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestNexoSeparation:
    """RN-36: NEXO → es_nexo=true, summed in total."""

    async def test_nexo_marked_in_preview(self, test_session: AsyncSession):
        """GIVEN a docente with NEXO role
        WHEN preview is calculated
        THEN es_nexo=True and total includes their amount."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        items, kpis = await service.calcular_preview(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        nexo_item = next(
            (i for i in items if i["usuario_id"] == data["nexo_user_id"]), None
        )
        assert nexo_item is not None
        assert nexo_item["es_nexo"] is True
        assert nexo_item["excluido_por_factura"] is False
        # NEXO has base 500 (TUTOR base) + no plus = 500
        assert nexo_item["total"] == 500

        # NEXO is counted in KPIs
        assert kpis["cantidad_nexos"] == 1
        # NEXO total is included in total_sin_factura
        assert kpis["total_sin_factura"] >= 500


# ══════════════════════════════════════════════════════════════════════════════
# 10.8 — KPI aggregation
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestKPIAggregation:
    """KPI aggregation — total_sin_factura vs total_con_factura."""

    async def test_kpis_match_preview(self, test_session: AsyncSession):
        """GIVEN a preview calculation
        WHEN KPIs are returned
        THEN they correctly aggregate totals."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        items, kpis = await service.calcular_preview(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        # Manual computation
        expected_sin_factura = sum(
            i["total"] for i in items if not i["excluido_por_factura"]
        )
        expected_con_factura = sum(
            i["total"] for i in items if i["excluido_por_factura"]
        )
        expected_nexos = sum(1 for i in items if i["es_nexo"])
        expected_excluidos = sum(1 for i in items if i["excluido_por_factura"])

        assert kpis["total_sin_factura"] == expected_sin_factura
        assert kpis["total_con_factura"] == expected_con_factura
        assert kpis["cantidad_docentes"] == len(items)
        assert kpis["cantidad_nexos"] == expected_nexos
        assert kpis["cantidad_excluidos_por_factura"] == expected_excluidos

    async def test_kpis_match_persist(self, test_session: AsyncSession):
        """GIVEN a persist calculation
        WHEN KPIs are returned
        THEN they correctly aggregate totals."""
        from app.services.liquidacion_service import LiquidacionService

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = LiquidacionService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created, kpis = await service.calcular_y_persistir(
            cohorte_id=data["cohorte_id"],
            periodo="2026-06",
        )

        expected_sin_factura = sum(
            liq.total for liq in created if not liq.excluido_por_factura
        )
        expected_con_factura = sum(
            liq.total for liq in created if liq.excluido_por_factura
        )

        assert kpis["total_sin_factura"] == expected_sin_factura
        assert kpis["total_con_factura"] == expected_con_factura
        assert kpis["cantidad_docentes"] == len(created)


# ══════════════════════════════════════════════════════════════════════════════
# 10.9 — FacturaService
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestFacturaService:
    """FacturaService CRUD + estado transition."""

    async def test_crear_factura(self, test_session: AsyncSession):
        """GIVEN a facturante user
        WHEN crear is called
        THEN a Factura is created with estado=Pendiente."""
        from app.services.factura_service import FacturaService
        from app.schemas.factura import FacturaCreate

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = FacturaService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        factura_data = FacturaCreate(
            usuario_id=data["facturante_user_id"],
            periodo="2026-06",
            detalle="Factura de prueba",
        )
        factura = await service.crear(factura_data)

        assert factura.usuario_id == data["facturante_user_id"]
        assert factura.periodo == "2026-06"
        assert factura.detalle == "Factura de prueba"
        assert factura.estado == EstadoFactura.PENDIENTE
        assert factura.abonada_at is None

    async def test_cambiar_estado_pendiente_a_abonada(
        self, test_session: AsyncSession,
    ):
        """GIVEN a factura in Pendiente state
        WHEN cambiar_estado is called with Abonada
        THEN estado transitions to Abonada and abonada_at is set."""
        from app.services.factura_service import FacturaService
        from app.schemas.factura import FacturaCreate

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = FacturaService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        factura = await service.crear(FacturaCreate(
            usuario_id=data["facturante_user_id"],
            periodo="2026-06",
            detalle="Factura de prueba",
        ))

        updated = await service.cambiar_estado(factura.id, EstadoFactura.ABONADA)

        assert updated.estado == EstadoFactura.ABONADA
        assert updated.abonada_at is not None

    async def test_reject_reverse_transition(self, test_session: AsyncSession):
        """GIVEN a factura in Abonada state
        WHEN cambiar_estado is called again
        THEN ValueError is raised (409)."""
        from app.services.factura_service import FacturaService
        from app.schemas.factura import FacturaCreate

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = FacturaService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        factura = await service.crear(FacturaCreate(
            usuario_id=data["facturante_user_id"],
            periodo="2026-06",
            detalle="Factura de prueba",
        ))

        await service.cambiar_estado(factura.id, EstadoFactura.ABONADA)

        with pytest.raises(ValueError, match="Cannot transition"):
            await service.cambiar_estado(factura.id, EstadoFactura.ABONADA)

    async def test_crear_factura_non_facturante_rejected(
        self, test_session: AsyncSession,
    ):
        """GIVEN a non-facturante user
        WHEN crear is called
        THEN ValueError is raised (400)."""
        from app.services.factura_service import FacturaService
        from app.schemas.factura import FacturaCreate

        data = await _seed_liquidacion_test_data(test_session, TENANT_A)
        service = FacturaService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        with pytest.raises(ValueError, match="not a facturante"):
            await service.crear(FacturaCreate(
                usuario_id=data["profe_user_id"],  # This user is NOT facturante
                periodo="2026-06",
                detalle="Factura de prueba",
            ))


# ══════════════════════════════════════════════════════════════════════════════
# 10.11 — SalarioService CRUD
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestSalarioService:
    """SalarioService CRUD — create, update, soft delete."""

    async def test_crear_salario_base(self, test_session: AsyncSession):
        """GIVEN a tenant
        WHEN crear_base is called
        THEN a SalarioBase record is created."""
        from app.services.salario_service import SalarioService
        from app.schemas.salario_base import SalarioBaseCreate

        data = await _seed_academic_structure(test_session, TENANT_A)
        service = SalarioService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        result = await service.crear_base(SalarioBaseCreate(
            rol="PROFESOR",
            monto=Decimal("1500"),
            desde=date(2026, 1, 1),
        ))

        assert result.rol == "PROFESOR"
        assert result.monto == Decimal("1500")
        assert result.tenant_id == TENANT_A

    async def test_actualizar_salario_base(self, test_session: AsyncSession):
        """GIVEN an existing SalarioBase
        WHEN actualizar_base is called
        THEN the record is updated."""
        from app.services.salario_service import SalarioService
        from app.schemas.salario_base import SalarioBaseCreate, SalarioBaseUpdate

        data = await _seed_academic_structure(test_session, TENANT_A)
        service = SalarioService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created = await service.crear_base(SalarioBaseCreate(
            rol="PROFESOR",
            monto=Decimal("1000"),
            desde=date(2026, 1, 1),
        ))

        updated = await service.actualizar_base(
            created.id,
            SalarioBaseUpdate(monto=Decimal("1200")),
        )

        assert updated.monto == Decimal("1200")
        assert updated.id == created.id

    async def test_eliminar_salario_base(self, test_session: AsyncSession):
        """GIVEN an existing SalarioBase
        WHEN eliminar_base is called
        THEN the record is soft-deleted."""
        from app.services.salario_service import SalarioService
        from app.schemas.salario_base import SalarioBaseCreate

        data = await _seed_academic_structure(test_session, TENANT_A)
        service = SalarioService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        created = await service.crear_base(SalarioBaseCreate(
            rol="PROFESOR",
            monto=Decimal("1000"),
            desde=date(2026, 1, 1),
        ))

        await service.eliminar_base(created.id)

        # Verify soft-deleted
        from app.repositories.salario_base_repository import SalarioBaseRepository
        repo = SalarioBaseRepository(test_session, tenant_id=TENANT_A)
        fetched = await repo.get(created.id)
        assert fetched is None  # get() filters by deleted_at IS NULL

        # But still exists in DB
        from sqlalchemy import select
        result = await test_session.execute(
            select(SalarioBase).where(SalarioBase.id == created.id)
        )
        raw = result.unique().scalar_one_or_none()
        assert raw is not None
        assert raw.deleted_at is not None

    async def test_crear_salario_plus(self, test_session: AsyncSession):
        """GIVEN a tenant
        WHEN crear_plus is called
        THEN a SalarioPlus record is created."""
        from app.services.salario_service import SalarioService
        from app.schemas.salario_plus import SalarioPlusCreate

        data = await _seed_academic_structure(test_session, TENANT_A)
        service = SalarioService(
            db=test_session,
            tenant_id=TENANT_A,
            actor_id=data["profe_user_id"],
        )

        result = await service.crear_plus(SalarioPlusCreate(
            grupo="LABORATORIO",
            rol="PROFESOR",
            descripcion="Laboratorio avanzado",
            monto=Decimal("250"),
            desde=date(2026, 1, 1),
        ))

        assert result.grupo == "LABORATORIO"
        assert result.rol == "PROFESOR"
        assert result.monto == Decimal("250")
        assert result.tenant_id == TENANT_A


# ══════════════════════════════════════════════════════════════════════════════
# 10.12 — Permission guard tests
# ══════════════════════════════════════════════════════════════════════════════


class TestPermissionGuards:
    """All 6 permission endpoints return 403 without proper permission.

    Uses the same auth mocking pattern as test_c08_equipos.py:
    - Override get_current_user → return ALUMNO user
    - Override get_db → return AsyncMock (never actually used)
    - Patch resolve_effective_permissions to return empty set
    - Patch RolPermisoRepository.get_permiso_alcance to return 'global'
    """

    @staticmethod
    def _make_app():
        from app.main import create_app
        return create_app()

    @staticmethod
    def _mock_get_db():
        from unittest.mock import AsyncMock
        return AsyncMock(spec=object)

    async def _assert_403(self, app, method, path, **kwargs):
        """Helper: assert endpoint returns 403 for ALUMNO user."""
        from app.core.dependencies import get_current_user, get_db
        from unittest.mock import AsyncMock, patch

        user = _make_user(roles=["ALUMNO"])

        async def _override_user():
            return user

        app.dependency_overrides[get_current_user] = _override_user
        app.dependency_overrides[get_db] = self._mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository."
                "RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = set()
            mock_alcance.return_value = "global"

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                if method == "GET":
                    response = await client.get(path, **kwargs)
                elif method == "POST":
                    response = await client.post(path, **kwargs)
                else:
                    raise ValueError(f"Unknown method: {method}")

        app.dependency_overrides.clear()
        return response

    @pytest.mark.asyncio
    async def test_preview_requires_liquidaciones_ver(self):
        """GET /api/v1/liquidaciones/preview requires liquidaciones:ver."""
        app = self._make_app()
        response = await self._assert_403(
            app, "GET", "/api/v1/liquidaciones/preview",
            params={"cohorte_id": str(uuid.uuid4()), "periodo": "2026-06"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_calcular_requires_liquidaciones_calcular(self):
        """POST /api/v1/liquidaciones/calcular requires liquidaciones:calcular."""
        app = self._make_app()
        response = await self._assert_403(
            app, "POST", "/api/v1/liquidaciones/calcular",
            json={"cohorte_id": str(uuid.uuid4()), "periodo": "2026-06"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_listar_requires_liquidaciones_ver(self):
        """GET /api/v1/liquidaciones/ requires liquidaciones:ver."""
        app = self._make_app()
        response = await self._assert_403(app, "GET", "/api/v1/liquidaciones/")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_cerrar_requires_liquidaciones_cerrar(self):
        """POST /api/v1/liquidaciones/{id}/cerrar requires liquidaciones:cerrar."""
        app = self._make_app()
        response = await self._assert_403(
            app, "POST", f"/api/v1/liquidaciones/{uuid.uuid4()}/cerrar",
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_exportar_requires_liquidaciones_exportar(self):
        """GET /api/v1/liquidaciones/exportar requires liquidaciones:exportar."""
        app = self._make_app()
        response = await self._assert_403(
            app, "GET", "/api/v1/liquidaciones/exportar",
            params={"cohorte_id": str(uuid.uuid4()), "periodo": "2026-06"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_gestionar_facturas_requires_permission(self):
        """GET /api/v1/facturas/ requires liquidaciones:gestionar-facturas."""
        app = self._make_app()
        response = await self._assert_403(app, "GET", "/api/v1/facturas/")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_configurar_salarios_requires_permission(self):
        """GET /api/v1/salarios/base requires liquidaciones:ver (which ALUMNO lacks)."""
        app = self._make_app()
        response = await self._assert_403(app, "GET", "/api/v1/salarios/base")
        assert response.status_code == 403


# ══════════════════════════════════════════════════════════════════════════════
# 10.13 — Tenant isolation tests
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_liquidacion_tenant_isolation(test_session: AsyncSession):
    """GIVEN liquidaciones in tenant A
    WHEN tenant B lists liquidaciones
    THEN tenant B does not see tenant A's records."""
    from app.services.liquidacion_service import LiquidacionService

    # Seed for tenant A
    data_a = await _seed_liquidacion_test_data(test_session, TENANT_A)
    service_a = LiquidacionService(
        db=test_session,
        tenant_id=TENANT_A,
        actor_id=data_a["profe_user_id"],
    )
    await service_a.calcular_y_persistir(
        cohorte_id=data_a["cohorte_id"],
        periodo="2026-06",
    )

    # Seed for tenant B
    data_b = await _seed_liquidacion_test_data(test_session, TENANT_B)
    service_b = LiquidacionService(
        db=test_session,
        tenant_id=TENANT_B,
        actor_id=data_b["profe_user_id"],
    )
    await service_b.calcular_y_persistir(
        cohorte_id=data_b["cohorte_id"],
        periodo="2026-06",
    )

    # Tenant A only sees A's records
    items_a, total_a = await service_a.listar(
        cohorte_id=data_a["cohorte_id"],
        periodo="2026-06",
    )
    assert total_a == 4  # 4 docentes in tenant A

    # Tenant B does NOT see A's records
    items_b, total_b = await service_b.listar(
        cohorte_id=data_a["cohorte_id"],  # Try to access A's cohorte
        periodo="2026-06",
    )
    assert total_b == 0  # Tenant B cannot see A's cohorte


@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_factura_tenant_isolation(test_session: AsyncSession):
    """GIVEN facturas in tenant A
    WHEN tenant B queries facturas
    THEN tenant B does not see tenant A's records."""
    from app.services.factura_service import FacturaService
    from app.schemas.factura import FacturaCreate

    # Seed for both tenants
    data_a = await _seed_liquidacion_test_data(test_session, TENANT_A)
    data_b = await _seed_liquidacion_test_data(test_session, TENANT_B)

    # Create facturas in both tenants
    service_a = FacturaService(
        db=test_session, tenant_id=TENANT_A, actor_id=data_a["profe_user_id"],
    )
    await service_a.crear(FacturaCreate(
        usuario_id=data_a["facturante_user_id"],
        periodo="2026-06",
        detalle="Factura A",
    ))

    service_b = FacturaService(
        db=test_session, tenant_id=TENANT_B, actor_id=data_b["profe_user_id"],
    )
    await service_b.crear(FacturaCreate(
        usuario_id=data_b["facturante_user_id"],
        periodo="2026-06",
        detalle="Factura B",
    ))

    # Tenant A only sees A's facturas
    facturas_a = await service_a.listar()
    assert len(facturas_a) == 1
    assert facturas_a[0].detalle == "Factura A"

    # Tenant B only sees B's facturas
    facturas_b = await service_b.listar()
    assert len(facturas_b) == 1
    assert facturas_b[0].detalle == "Factura B"


@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_salario_tenant_isolation(test_session: AsyncSession):
    """GIVEN salarios in tenant A
    WHEN tenant B queries salarios
    THEN tenant B does not see tenant A's records."""
    from app.services.salario_service import SalarioService
    from app.schemas.salario_base import SalarioBaseCreate

    data_a = await _seed_academic_structure(test_session, TENANT_A)
    data_b = await _seed_academic_structure(test_session, TENANT_B)

    # Create salarios in both tenants
    service_a = SalarioService(
        db=test_session, tenant_id=TENANT_A, actor_id=data_a["profe_user_id"],
    )
    await service_a.crear_base(SalarioBaseCreate(
        rol="PROFESOR", monto=Decimal("1000"), desde=date(2026, 1, 1),
    ))

    service_b = SalarioService(
        db=test_session, tenant_id=TENANT_B, actor_id=data_b["profe_user_id"],
    )
    await service_b.crear_base(SalarioBaseCreate(
        rol="PROFESOR", monto=Decimal("2000"), desde=date(2026, 1, 1),
    ))

    bases_a = await service_a.listar_base()
    assert len(bases_a) == 1
    assert bases_a[0].monto == Decimal("1000")

    bases_b = await service_b.listar_base()
    assert len(bases_b) == 1
    assert bases_b[0].monto == Decimal("2000")


# ══════════════════════════════════════════════════════════════════════════════
# 10.14 — CSV export test
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_exportar_csv_generates_valid_csv(test_session: AsyncSession):
    """GIVEN persisted liquidaciones
    WHEN exportar_csv is called
    THEN valid CSV string is generated with header and data rows."""
    from app.services.liquidacion_service import LiquidacionService

    data = await _seed_liquidacion_test_data(test_session, TENANT_A)
    service = LiquidacionService(
        db=test_session,
        tenant_id=TENANT_A,
        actor_id=data["profe_user_id"],
    )

    # Create liquidaciones first
    await service.calcular_y_persistir(
        cohorte_id=data["cohorte_id"],
        periodo="2026-06",
    )

    # Export CSV
    csv_content = await service.exportar_csv(
        cohorte_id=data["cohorte_id"],
        periodo="2026-06",
    )

    # Verify CSV structure
    lines = csv_content.strip().split("\n")
    assert len(lines) >= 2  # Header + at least 1 data row

    # Header
    header = lines[0]
    assert "ID" in header
    assert "Usuario ID" in header
    assert "Rol" in header
    assert "Monto Base" in header
    assert "Monto Plus" in header
    assert "Total" in header
    assert "Es Nexo" in header
    assert "Excluido por Factura" in header
    assert "Estado" in header

    # Verify data rows (one per docente)
    assert len(lines) - 1 >= 4  # 4 docentes


# ══════════════════════════════════════════════════════════════════════════════
# 10.15 — Materia grupo_plus via API
# ══════════════════════════════════════════════════════════════════════════════


@pytest.mark.requires_db
@pytest.mark.asyncio
class TestMateriaGrupoPlusAPI:
    """Materia grupo_plus create, update, nullify via API."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    async def _create_materia_via_api(self, test_app, test_session, data, **overrides):
        """Helper: create a materia via API."""
        from app.core.dependencies import get_current_user, get_db

        user = _make_user(
            roles=["FINANZAS"],
            user_id=data["profe_user_id"],
            tenant_id=data["tenant_id"],
        )

        from app.core.tenancy import set_tenant
        set_tenant(data["tenant_id"])

        async def override_get_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = override_get_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        materia_data = {
            "codigo": "TEST101",
            "nombre": "Materia Test",
            **overrides,
        }
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/admin/materias",
                json=materia_data,
            )

        test_app.dependency_overrides.clear()
        return response

    async def test_create_materia_with_grupo_plus(self, test_app, test_session):
        """GIVEN valid materia data with grupo_plus
        WHEN POST /api/v1/materias
        THEN materia is created with grupo_plus."""
        data = await _seed_academic_structure(test_session, TENANT_A)
        from app.core.dependencies import get_current_user, get_db

        # Use a user_id NOT in the DB → resolve_effective_permissions
        # falls back to CurrentUser.roles=["FINANZAS"] (legacy path).
        user = _make_user(
            roles=["FINANZAS"],
            user_id=uuid.uuid4(),
            tenant_id=data["tenant_id"],
        )

        from app.core.tenancy import set_tenant
        set_tenant(data["tenant_id"])

        async def override_get_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = override_get_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/admin/materias",
                json={
                    "codigo": "GRUPO101",
                    "nombre": "Materia con Grupo",
                    "grupo_plus": "LABORATORIO",
                },
            )

        assert response.status_code == 201
        body = response.json()
        assert body.get("grupo_plus") == "LABORATORIO"

        test_app.dependency_overrides.clear()

    async def test_create_materia_without_grupo_plus(self, test_app, test_session):
        """GIVEN valid materia data without grupo_plus
        WHEN POST /api/v1/materias
        THEN materia is created with grupo_plus=None."""
        data = await _seed_academic_structure(test_session, TENANT_A)
        from app.core.dependencies import get_current_user, get_db

        user = _make_user(
            roles=["FINANZAS"],
            user_id=uuid.uuid4(),
            tenant_id=data["tenant_id"],
        )

        from app.core.tenancy import set_tenant
        set_tenant(data["tenant_id"])

        async def override_get_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = override_get_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/admin/materias",
                json={
                    "codigo": "TEORIA101",
                    "nombre": "Teoría 101",
                    # No grupo_plus
                },
            )

        assert response.status_code == 201
        body = response.json()
        assert body.get("grupo_plus") is None

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 10.16 — Migration test
# ══════════════════════════════════════════════════════════════════════════════

C18_REVISION = "33b54e9e12d6"
PRE_C18_REVISION = "b0c1d2e3f4a5"  # 016_fix_auditoria_ver_alcance_coordinador
TEST_DB_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test"


def _run_alembic(*args: str) -> str:
    """Run ``alembic <args>`` via subprocess and return stdout+stderr."""
    import os
    import subprocess
    import sys

    alembic_dir = os.path.join(os.path.dirname(__file__), "..")
    env = {**os.environ, "DATABASE_URL": TEST_DB_URL}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        capture_output=True,
        text=True,
        cwd=alembic_dir,
        env=env,
    )
    if result.returncode != 0:
        msg = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"alembic {' '.join(args)} failed:\n{msg}")
    return result.stdout + result.stderr


def _table_exists(table: str) -> bool:
    """Check if *table* exists in the test database."""
    import asyncio
    import asyncpg

    async def _check() -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.tables "
                "  WHERE table_schema = 'public' AND table_name = $1"
                ")",
                table,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    return asyncio.run(_check())


def _drop_all_tables():
    """Drop EVERY public table, type, function in the test database."""
    import asyncio
    import asyncpg

    async def _drop():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            tables = await conn.fetch(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
            )
            for row in tables:
                await conn.execute(f'DROP TABLE IF EXISTS "{row["table_name"]}" CASCADE')

            types = await conn.fetch(
                "SELECT typname FROM pg_type "
                "WHERE typtype = 'e' AND typnamespace = ("
                "  SELECT oid FROM pg_namespace WHERE nspname = 'public'"
                ")"
            )
            for row in types:
                await conn.execute(f'DROP TYPE IF EXISTS {row["typname"]} CASCADE')

            funcs = await conn.fetch(
                "SELECT routine_name FROM information_schema.routines "
                "WHERE specific_schema = 'public'"
            )
            for row in funcs:
                await conn.execute(f'DROP FUNCTION IF EXISTS {row["routine_name"]} CASCADE')

            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_drop())


@pytest.mark.requires_db
def test_migration_c18_applies_and_rolls_back():
    """GIVEN migrations up to 016 applied
    WHEN C-18 migration is applied (upgrade to 33b54e9e12d6)
    THEN liquidacion, factura, salario_base, salario_plus tables exist
    WHEN C-18 migration is rolled back (downgrade to b0c1d2e3f4a5)
    THEN those tables are dropped
    WHEN C-18 migration is re-applied (upgrade to 33b54e9e12d6)
    THEN those tables are re-created.

    Cleanup: leaves all tables in place so other tests
    (which rely on ddl_setup) continue to work.
    """
    _drop_all_tables()

    # ── Apply migrations up to 016 (pre-C-18) ─────────────────────
    _run_alembic("upgrade", PRE_C18_REVISION)
    assert _table_exists("tenant"), "tenant should exist before C-18"
    assert _table_exists("materia"), "materia should exist before C-18"
    assert not _table_exists("liquidacion"), "liquidacion should NOT exist before C-18"
    assert not _table_exists("salario_base"), "salario_base should NOT exist before C-18"

    # ── Apply C-18 migration ──────────────────────────────────────
    _run_alembic("upgrade", C18_REVISION)
    assert _table_exists("liquidacion"), "liquidacion should exist after C-18"
    assert _table_exists("factura"), "factura should exist after C-18"
    assert _table_exists("salario_base"), "salario_base should exist after C-18"
    assert _table_exists("salario_plus"), "salario_plus should exist after C-18"

    # Check that materia has grupo_plus column
    async def _check_column():
        import asyncpg
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.columns "
                "  WHERE table_schema = 'public' "
                "    AND table_name = 'materia' AND column_name = 'grupo_plus'"
                ")"
            )
            return row[0] if row else False
        finally:
            await conn.close()

    import asyncio
    assert asyncio.run(_check_column()), "materia.grupo_plus should exist after C-18"

    # ── Downgrade C-18 (revert to 016) ────────────────────────────
    _run_alembic("downgrade", PRE_C18_REVISION)
    assert not _table_exists("liquidacion"), "liquidacion should be dropped after downgrade"
    assert not _table_exists("factura"), "factura should be dropped after downgrade"
    assert not _table_exists("salario_base"), "salario_base should be dropped after downgrade"
    assert not _table_exists("salario_plus"), "salario_plus should be dropped after downgrade"
    assert _table_exists("tenant"), "tenant should survive downgrade"
    assert _table_exists("user"), "user should survive downgrade"

    # Verify grupo_plus column is gone
    import asyncio
    assert not asyncio.run(_check_column()), "materia.grupo_plus should be dropped after downgrade"

    # ── Re-apply C-18 ─────────────────────────────────────────────
    _run_alembic("upgrade", C18_REVISION)
    assert _table_exists("liquidacion"), "liquidacion should exist after re-apply"
    assert _table_exists("factura"), "factura should exist after re-apply"

    # ── Apply remaining migrations (017 etc.) for ddl_setup compat ─
    _run_alembic("upgrade", "head")
    assert _table_exists("liquidacion"), "liquidacion should still exist at head"

    # ── Restore ALL model tables for subsequent tests ─────────────
    _restore_all_tables()


def _restore_all_tables():
    """Re-create ALL tables in the test database via model metadata."""
    from sqlalchemy import create_engine
    from app.core.database import Base

    import app.models  # noqa: F401 — registers all models in Base.metadata

    sync_url = TEST_DB_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url)
    try:
        Base.metadata.create_all(engine, checkfirst=True)
    finally:
        engine.dispose()
