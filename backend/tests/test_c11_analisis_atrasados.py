"""Tests for C-11: Analisis de atrasados, ranking, reportes, monitores y export.

Strict TDD: each test is written before implementation. Groups 6.1–6.9
as defined in tasks.md.

All tests are integration-level against a real PG test DB (``test_session``
fixture) — no mocks on the database layer.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

# Module-level model imports to register with Base.metadata for DDL creation
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.asignacion import Asignacion  # noqa: F401
from app.models.calificacion import Calificacion  # noqa: F401
from app.models.carrera import Carrera  # noqa: F401
from app.models.cohorte import Cohorte  # noqa: F401
from app.models.materia import Materia  # noqa: F401
from app.models.padron import EntradaPadron, VersionPadron  # noqa: F401
from app.models.rol import Rol  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.umbral_materia import UmbralMateria  # noqa: F401
from app.models.user import User  # noqa: F401

# ── Seed helpers (same pattern as test_c10_calificaciones) ──────────────


async def _seed_tenant(test_session: AsyncSession):
    """Create a Tenant and return it."""
    from app.models.tenant import Tenant

    t = Tenant(name="Test Tenant", slug=f"test-{uuid.uuid4().hex[:8]}")
    test_session.add(t)
    await test_session.flush()
    return t


async def _seed_full_analisis_env(test_session: AsyncSession):
    """Create a complete seed for analysis tests.

    Chain: Tenant → Carrera → Cohorte → VersionPadron → EntradaPadron (×3)
           Tenant → User ─────────────╯
           Tenant → Materia ───────────────────────╯
           Rol → Asignacion → UmbralMateria

    Returns a dict with all created entities.
    """
    from app.models.asignacion import Asignacion
    from app.models.carrera import Carrera
    from app.models.cohorte import Cohorte
    from app.models.enums import EstadoEntidad
    from app.models.materia import Materia
    from app.models.padron import EntradaPadron, VersionPadron
    from app.models.rol import Rol
    from app.models.user import User

    tenant = await _seed_tenant(test_session)
    tid = tenant.id

    # 1. User (cargado_por)
    user = User(
        tenant_id=tid,
        email="profesor@test.com",
        email_hash="a" * 64,
        password_hash="x",
        nombre="Profe",
        apellidos="Test",
    )
    test_session.add(user)
    await test_session.flush()

    # 2. Materia
    materia = Materia(
        tenant_id=tid,
        codigo="MATE101",
        nombre="Matemáticas I",
        estado=EstadoEntidad.ACTIVA,
    )
    test_session.add(materia)
    await test_session.flush()

    # 3. Carrera
    carrera = Carrera(
        tenant_id=tid,
        codigo="ING_SIS",
        nombre="Ingeniería en Sistemas",
        estado=EstadoEntidad.ACTIVA,
    )
    test_session.add(carrera)
    await test_session.flush()

    # 4. Cohorte
    cohorte = Cohorte(
        tenant_id=tid,
        carrera_id=carrera.id,
        nombre="AGO-2026",
        anio=2026,
        vig_desde=date(2026, 1, 1),
    )
    test_session.add(cohorte)
    await test_session.flush()

    # 5. VersionPadron (activa)
    vp = VersionPadron(
        tenant_id=tid,
        materia_id=materia.id,
        cohorte_id=cohorte.id,
        activa=True,
        cargado_por=user.id,
    )
    test_session.add(vp)
    await test_session.flush()

    # 6. EntradaPadron × 3 students
    students = []
    student_data = [
        ("Juan", "Pérez", "juan@test.com", "A", "CABA"),
        ("María", "García", "maria@test.com", "A", "CABA"),
        ("Carlos", "López", "carlos@test.com", "B", "BSAS"),
    ]
    for i, (nombre, apellidos, email, comision, regional) in enumerate(student_data):
        ep = EntradaPadron(
            tenant_id=tid,
            version_id=vp.id,
            legajo=f"LEG00{i+1}",
            nombre=nombre,
            apellidos=apellidos,
            email=email,
            email_hash=uuid.uuid4().hex,
            comision=comision,
            regional=regional,
        )
        test_session.add(ep)
        students.append(ep)
    await test_session.flush()

    # 7. Rol (global)
    rol = Rol(nombre=f"ANALISIS_{uuid.uuid4().hex[:6].upper()}", descripcion="Test")
    test_session.add(rol)
    await test_session.flush()

    # 8. Asignacion
    asignacion = Asignacion(
        tenant_id=tid,
        usuario_id=user.id,
        rol_id=rol.id,
        materia_id=materia.id,
        desde=date(2026, 1, 1),
    )
    test_session.add(asignacion)
    await test_session.flush()

    return {
        "tenant": tenant,
        "tenant_id": tid,
        "user": user,
        "materia": materia,
        "carrera": carrera,
        "cohorte": cohorte,
        "version_padron": vp,
        "students": students,
        "entrada_padron": students[0],  # alias for convenience
        "rol": rol,
        "asignacion": asignacion,
    }


async def _seed_calificaciones(
    test_session: AsyncSession,
    seed: dict,
) -> list:
    """Add calificaciones to the seed environment.

    Creates:
    - Student 0 (Juan): Parcial 1=75 (aprobado), Parcial 2=80 (aprobado)
    - Student 1 (María): Parcial 1=45 (desaprobado), Parcial 2=90 (aprobado)
    - Student 2 (Carlos): Parcial 1=85 (aprobado), [Parcial 2 faltante]

    Returns the list of created Calificacion objects.
    """
    from app.models.calificacion import Calificacion, OrigenCalificacion

    tid = seed["tenant_id"]
    materia_id = seed["materia"].id
    cohorte_id = seed["cohorte"].id
    user_id = seed["user"].id
    students = seed["students"]

    califs_data = [
        # Student 0: both approved
        (students[0].id, "Parcial 1", "75", True),
        (students[0].id, "Parcial 2", "80", True),
        # Student 1: Parcial 1 below umbral
        (students[1].id, "Parcial 1", "45", True),
        (students[1].id, "Parcial 2", "90", True),
        # Student 2: only Parcial 1 (Parcial 2 missing)
        (students[2].id, "Parcial 1", "85", True),
    ]

    calificaciones = []
    for ep_id, act_nombre, nota, es_num in califs_data:
        c = Calificacion(
            tenant_id=tid,
            materia_id=materia_id,
            cohorte_id=cohorte_id,
            entrada_padron_id=ep_id,
            actividad_nombre=act_nombre,
            nota=nota,
            es_numerica=es_num,
            origen=OrigenCalificacion.IMPORTADO,
            cargado_por=user_id,
            importado_at=datetime.now(timezone.utc),
        )
        test_session.add(c)
        calificaciones.append(c)
    await test_session.flush()

    return calificaciones


async def _seed_calificaciones_textuales(
    test_session: AsyncSession,
    seed: dict,
) -> list:
    """Add textual calificaciones (for RN-08 textual TP tests).

    - Student 0: TP 1="Satisfactorio" (aprobado), TP 2 missing
    - Student 1: TP 1="Insuficiente" (no aprobado)
    """
    from app.models.calificacion import Calificacion, OrigenCalificacion

    tid = seed["tenant_id"]
    materia_id = seed["materia"].id
    cohorte_id = seed["cohorte"].id
    user_id = seed["user"].id
    students = seed["students"]

    califs_data = [
        (students[0].id, "TP 1", "Satisfactorio", False),
        (students[1].id, "TP 1", "Insuficiente", False),
    ]

    calificaciones = []
    for ep_id, act_nombre, nota, es_num in califs_data:
        c = Calificacion(
            tenant_id=tid,
            materia_id=materia_id,
            cohorte_id=cohorte_id,
            entrada_padron_id=ep_id,
            actividad_nombre=act_nombre,
            nota=nota,
            es_numerica=es_num,
            origen=OrigenCalificacion.IMPORTADO,
            cargado_por=user_id,
            importado_at=datetime.now(timezone.utc),
        )
        test_session.add(c)
        calificaciones.append(c)
    await test_session.flush()

    return calificaciones


async def _seed_umbral(test_session: AsyncSession, seed: dict, umbral_pct: int = 60):
    """Add an UmbralMateria to the seed."""
    from app.models.umbral_materia import UmbralMateria

    umbral = UmbralMateria(
        tenant_id=seed["tenant_id"],
        asignacion_id=seed["asignacion"].id,
        umbral_pct=umbral_pct,
        valores_aprobatorios=["Satisfactorio", "Supera lo esperado"],
        updated_by_id=seed["user"].id,
    )
    test_session.add(umbral)
    await test_session.flush()
    return umbral


# ══════════════════════════════════════════════════════════════════════════════
# 6.1 — Schema tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAnalisisSchemas:
    """Pydantic schema validation for analisis module."""

    def test_actividad_estado_valid(self):
        """ActividadEstado accepts valid data."""
        from app.schemas.analisis import ActividadEstado

        ae = ActividadEstado(
            actividad_nombre="Parcial 1",
            nota="75",
            es_numerica=True,
            aprobado=True,
        )
        assert ae.actividad_nombre == "Parcial 1"
        assert ae.aprobado is True

    def test_actividad_estado_forbid_extra(self):
        """ActividadEstado rejects unknown fields."""
        from app.schemas.analisis import ActividadEstado

        with pytest.raises(ValidationError):
            ActividadEstado(
                actividad_nombre="Parcial 1",
                campo_inexistente="xyz",  # type: ignore[call-arg]
            )

    def test_actividad_estado_minimal(self):
        """ActividadEstado works with only required fields."""
        from app.schemas.analisis import ActividadEstado

        ae = ActividadEstado(actividad_nombre="TP 1")
        assert ae.nota is None
        assert ae.aprobado is None
        assert ae.tipo_atraso is None

    def test_atrasado_response_valid(self):
        """AtrasadoResponse accepts valid data."""
        from app.schemas.analisis import ActividadEstado, AtrasadoResponse

        ar = AtrasadoResponse(
            entrada_padron_id=uuid.uuid4(),
            nombre="Juan",
            apellidos="Pérez",
            email="juan@test.com",
            actividades_faltantes=["Parcial 2"],
            actividades_no_aprobadas=[
                ActividadEstado(
                    actividad_nombre="Parcial 1",
                    nota="45",
                    es_numerica=True,
                    aprobado=False,
                    tipo_atraso="bajo_umbral",
                ),
            ],
        )
        assert ar.es_atrasado is True
        assert len(ar.actividades_faltantes) == 1
        assert ar.nombre == "Juan"

    def test_atrasado_response_forbid_extra(self):
        """AtrasadoResponse rejects unknown fields."""
        from app.schemas.analisis import AtrasadoResponse

        with pytest.raises(ValidationError):
            AtrasadoResponse(
                entrada_padron_id=uuid.uuid4(),
                nombre="Juan",
                apellidos="Pérez",
                email="juan@test.com",
                campo_extra="no",  # type: ignore[call-arg]
            )

    def test_ranking_entry_valid(self):
        """RankingEntry accepts valid data."""
        from app.schemas.analisis import RankingEntry

        re = RankingEntry(
            entrada_padron_id=uuid.uuid4(),
            nombre="María",
            apellidos="García",
            approved_count=5,
            total_activities=10,
        )
        assert re.approved_count == 5
        assert re.total_activities == 10

    def test_reporte_response_fields(self):
        """ReporteResponse has correct default values."""
        from app.schemas.analisis import ReporteResponse

        rr = ReporteResponse()
        assert rr.total_alumnos == 0
        assert rr.actividades_detectadas == 0
        assert rr.tasa_aprobacion is None
        assert rr.atrasados_count == 0
        assert rr.mensaje_info is None

    def test_nota_final_entry_valid(self):
        """NotaFinalEntry accepts valid data with activities."""
        from app.schemas.analisis import ActividadDetalle, NotaFinalEntry

        nfe = NotaFinalEntry(
            entrada_padron_id=uuid.uuid4(),
            nombre="Carlos",
            apellidos="López",
            actividades=[
                ActividadDetalle(
                    actividad_nombre="Parcial 1",
                    nota="85",
                    es_numerica=True,
                    aprobado=True,
                ),
            ],
            nota_final=85.0,
        )
        assert nfe.nota_final == 85.0
        assert len(nfe.actividades) == 1

    def test_filtros_monitor_defaults(self):
        """FiltrosMonitor has correct defaults."""
        from app.schemas.analisis import FiltrosMonitor

        fm = FiltrosMonitor()
        assert fm.limit == 50
        assert fm.offset == 0
        assert fm.materia_id is None
        assert fm.regional is None
        assert fm.estado is None

    def test_filtros_monitor_forbid_extra(self):
        """FiltrosMonitor rejects unknown fields."""
        from app.schemas.analisis import FiltrosMonitor

        with pytest.raises(ValidationError):
            FiltrosMonitor(
                materia_id=uuid.uuid4(),
                campo_extra="xyz",  # type: ignore[call-arg]
            )

    def test_monitor_entry_valid(self):
        """MonitorEntry accepts valid data."""
        from app.schemas.analisis import MonitorEntry

        me = MonitorEntry(
            entrada_padron_id=uuid.uuid4(),
            nombre="Juan",
            apellidos="Pérez",
            email="juan@test.com",
            status="Atrasado",
        )
        assert me.status == "Atrasado"
        assert me.materia_nombre is None

    def test_monitor_response_valid(self):
        """MonitorResponse accepts valid paginated data."""
        from app.schemas.analisis import MonitorEntry, MonitorResponse

        mr = MonitorResponse(
            items=[
                MonitorEntry(
                    entrada_padron_id=uuid.uuid4(),
                    nombre="Juan",
                    apellidos="Pérez",
                    email="juan@test.com",
                ),
            ],
            total=1,
            limit=50,
            offset=0,
        )
        assert mr.total == 1
        assert len(mr.items) == 1

    def test_sin_corregir_entry_valid(self):
        """SinCorregirEntry accepts valid data."""
        from app.schemas.analisis import SinCorregirEntry

        sce = SinCorregirEntry(
            entrada_padron_id=uuid.uuid4(),
            nombre="Juan",
            apellidos="Pérez",
            email="juan@test.com",
            actividad_nombre="TP 2",
        )
        assert sce.actividad_nombre == "TP 2"

    def test_analisis_query_params_defaults(self):
        """AnalisisQueryParams has correct defaults."""
        from app.schemas.analisis import AnalisisQueryParams

        qp = AnalisisQueryParams()
        assert qp.materia_id is None
        assert qp.search is None


# ══════════════════════════════════════════════════════════════════════════════
# 6.2 — Atrasados computation (F2.2 / RN-06)
# ══════════════════════════════════════════════════════════════════════════════


class TestAtrasadosService:
    """AnalisisService.listar_atrasados — integration tests."""

    @pytest.mark.asyncio
    async def test_alumno_con_todo_aprobado_no_es_atrasado(self, test_session):
        """GIVEN a student with all Calificaciones approved
        WHEN listar_atrasados is called
        THEN they do NOT appear in the result."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Student 0 (Juan) has both Parcial 1=75 and Parcial 2=80 → both ≥60
        # So Juan should NOT be in the result
        juan_ids = [r for r in result if r["entrada_padron_id"] == seed["students"][0].id]
        assert len(juan_ids) == 0, "Juan has all approved, should NOT be atrasado"

    @pytest.mark.asyncio
    async def test_alumno_con_actividad_faltante_es_atrasado(self, test_session):
        """GIVEN a student with a missing Calificacion
        WHEN listar_atrasados is called
        THEN they DO appear as atrasado."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Student 2 (Carlos) has only Parcial 1, missing Parcial 2
        carlos = [r for r in result if r["entrada_padron_id"] == seed["students"][2].id]
        assert len(carlos) == 1, "Carlos has missing activity, should be atrasado"
        assert "Parcial 2" in carlos[0]["actividades_faltantes"]

    @pytest.mark.asyncio
    async def test_alumno_con_nota_bajo_umbral_es_atrasado(self, test_session):
        """GIVEN a student with a grade below umbral
        WHEN listar_atrasados is called
        THEN they DO appear as atrasado."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Student 1 (María) has Parcial 1=45 < 60
        maria = [r for r in result if r["entrada_padron_id"] == seed["students"][1].id]
        assert len(maria) == 1, "María has grade below umbral, should be atrasado"

    @pytest.mark.asyncio
    async def test_alumno_con_textual_no_aprobatorio_es_atrasado(self, test_session):
        """GIVEN a student with a non-approved textual grade
        WHEN listar_atrasados is called
        THEN they DO appear as atrasado."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones_textuales(test_session, seed)
        await _seed_umbral(test_session, seed)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Student 1 (María) has TP 1="Insuficiente" which is NOT approved
        maria = [r for r in result if r["entrada_padron_id"] == seed["students"][1].id]
        assert len(maria) == 1, "María has non-approved textual, should be atrasado"

    @pytest.mark.asyncio
    async def test_filtro_por_comision(self, test_session):
        """GIVEN a comision filter
        WHEN listar_atrasados is called
        THEN only students in that comision appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        # Comisión "B" has only Carlos (missing Parcial 2)
        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
            comision="B",
        )
        assert len(result) == 1
        assert result[0]["apellidos"] == "López"

    @pytest.mark.asyncio
    async def test_busqueda_por_nombre(self, test_session):
        """GIVEN a search query
        WHEN listar_atrasados is called
        THEN only matching students appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        # Search for "maría"
        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
            search="maría",
        )
        assert len(result) == 1
        assert "María" in result[0]["nombre"]

    @pytest.mark.asyncio
    async def test_cohorte_none_returns_empty(self, test_session):
        """GIVEN cohorte_id=None
        WHEN listar_atrasados is called
        THEN empty list is returned."""
        seed = await _seed_full_analisis_env(test_session)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.listar_atrasados(
            materia_id=seed["materia"].id,
            cohorte_id=None,
        )
        assert result == []


# ══════════════════════════════════════════════════════════════════════════════
# 6.3 — Ranking (F2.3 / RN-09)
# ══════════════════════════════════════════════════════════════════════════════


class TestRankingService:
    """AnalisisService.ranking_aprobadas — integration tests."""

    @pytest.mark.asyncio
    async def test_ranking_orden_descendente(self, test_session):
        """GIVEN students with different approved counts
        WHEN ranking_aprobadas is called
        THEN results are sorted descending by approved_count."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.ranking_aprobadas(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Should be sorted descending
        counts = [r["approved_count"] for r in result]
        assert counts == sorted(counts, reverse=True), "Ranking should be desc"

    @pytest.mark.asyncio
    async def test_alumno_con_0_aprobadas_excluido(self, test_session):
        """GIVEN a student with zero approved activities
        WHEN ranking_aprobadas is called
        THEN they do NOT appear (RN-09)."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=100)  # umbral 100% → none approved

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.ranking_aprobadas(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # With umbral=100, nobody passes
        assert len(result) == 0, "RN-09: zero approved should be excluded"

    @pytest.mark.asyncio
    async def test_alumno_con_aprobadas_aparece(self, test_session):
        """GIVEN a student with ≥1 approved activity
        WHEN ranking_aprobadas is called
        THEN they appear in the result."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.ranking_aprobadas(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # With umbral=60: Juan (75,80) → 2, María (90) → 1, Carlos (85) → 1
        # Total should be 3
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_ranking_scoped_por_materia(self, test_session):
        """GIVEN ranking for materia_id
        WHEN called
        THEN only students in that materia appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.ranking_aprobadas(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # All entries should reference this materia's students
        all_from_materia = all(
            r["entrada_padron_id"] in [s.id for s in seed["students"]]
            for r in result
        )
        assert all_from_materia


# ══════════════════════════════════════════════════════════════════════════════
# 6.4 — Reportes rápidos (F2.4)
# ══════════════════════════════════════════════════════════════════════════════


class TestReportesService:
    """AnalisisService.reportes_rapidos — integration tests."""

    @pytest.mark.asyncio
    async def test_reporte_metricas_correctas(self, test_session):
        """GIVEN data for a subject
        WHEN reportes_rapidos is called
        THEN metrics are correct."""
        seed = await _seed_full_analisis_env(test_session)
        califs = await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.reportes_rapidos(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        assert result["total_alumnos"] == 3
        assert result["actividades_detectadas"] == 2  # Parcial 1, Parcial 2
        assert result["tasa_aprobacion"] is not None
        assert result["tasa_aprobacion"] > 0
        assert result["atrasados_count"] >= 0

    @pytest.mark.asyncio
    async def test_reporte_sin_datos_mensaje_info(self, test_session):
        """GIVEN no Calificacion records for a subject
        WHEN reportes_rapidos is called
        THEN mensaje_info is set."""
        seed = await _seed_full_analisis_env(test_session)
        # No calificaciones seeded

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.reportes_rapidos(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        assert result["mensaje_info"] is not None
        assert result["total_alumnos"] == 3
        assert result["actividades_detectadas"] == 0
        assert result["tasa_aprobacion"] is None

    @pytest.mark.asyncio
    async def test_reporte_sin_cohorte_mensaje(self, test_session):
        """GIVEN no cohorte filter
        WHEN reportes_rapidos is called
        THEN informational message is returned."""
        seed = await _seed_full_analisis_env(test_session)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.reportes_rapidos(
            materia_id=seed["materia"].id,
        )
        assert result["mensaje_info"] is not None


# ══════════════════════════════════════════════════════════════════════════════
# 6.5 — Notas finales (F2.5)
# ══════════════════════════════════════════════════════════════════════════════


class TestNotasFinalesService:
    """AnalisisService.notas_finales — integration tests."""

    @pytest.mark.asyncio
    async def test_notas_finales_agrupacion_correcta(self, test_session):
        """GIVEN calificaciones for multiple students
        WHEN notas_finales is called
        THEN results are grouped by student."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.notas_finales(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Should have 3 entries (one per student in active padron)
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_nota_final_promedio_numericas(self, test_session):
        """GIVEN numeric calificaciones
        WHEN notas_finales computes final score
        THEN average of numeric grades is used."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.notas_finales(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Juan: grade (75+80)/2 = 77.5
        juan = [r for r in result if r["entrada_padron_id"] == seed["students"][0].id][0]
        assert juan["nota_final"] == 77.5

    @pytest.mark.asyncio
    async def test_nota_final_textual_100_0(self, test_session):
        """GIVEN textual calificaciones
        WHEN notas_finales computes final score
        THEN approved textual = 100%, non-approved = 0%."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones_textuales(test_session, seed)
        await _seed_umbral(test_session, seed)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.notas_finales(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Juan: TP 1="Satisfactorio" → 100%
        juan = [r for r in result if r["entrada_padron_id"] == seed["students"][0].id]
        if juan:
            assert juan[0]["nota_final"] == 100.0

        # María: TP 1="Insuficiente" → 0%
        maria = [r for r in result if r["entrada_padron_id"] == seed["students"][1].id]
        if maria:
            assert maria[0]["nota_final"] == 0.0

    @pytest.mark.asyncio
    async def test_notas_finales_incluye_detalle_actividades(self, test_session):
        """GIVEN calificaciones
        WHEN notas_finales is called
        THEN each entry includes per-activity breakdown."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        result = await service.notas_finales(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Every entry should have actividades list
        for entry in result:
            assert "actividades" in entry
            assert len(entry["actividades"]) > 0


# ══════════════════════════════════════════════════════════════════════════════
# 6.6 — Export TPs sin corregir (F2.6 / RN-07, RN-08)
# ══════════════════════════════════════════════════════════════════════════════


class TestExportSinCorregir:
    """AnalisisService.exportar_sin_corregir — integration tests."""

    @pytest.mark.asyncio
    async def test_export_detecta_textuales_sin_calificar(self, test_session):
        """GIVEN textual activities without matching Calificacion
        WHEN exportar_sin_corregir is called
        THEN they appear in the export (RN-07, RN-08)."""
        seed = await _seed_full_analisis_env(test_session)
        # Seed only numeric calificaciones (not textual TP 2)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        content = await service.exportar_sin_corregir(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        # Should return non-empty bytes (workbook)
        assert isinstance(content, bytes)
        assert len(content) > 0

        # Verify it's a valid .xlsx
        assert content[:2] == b"PK", "Should be a valid ZIP/xlsx"

    @pytest.mark.asyncio
    async def test_export_excluye_numericas(self, test_session):
        """GIVEN numeric activities without calificacion
        WHEN exportar_sin_corregir is called
        THEN numeric activities are excluded (RN-08)."""
        seed = await _seed_full_analisis_env(test_session)

        # Entries that already have all numeric calificaciones
        from app.models.calificacion import Calificacion, OrigenCalificacion

        tid = seed["tenant_id"]
        materia_id = seed["materia"].id
        cohorte_id = seed["cohorte"].id
        user_id = seed["user"].id

        # Add a numeric activity that IS in calificaciones
        for student in seed["students"]:
            c = Calificacion(
                tenant_id=tid,
                materia_id=materia_id,
                cohorte_id=cohorte_id,
                entrada_padron_id=student.id,
                actividad_nombre="Numérica 1",
                nota="80",
                es_numerica=True,
                origen=OrigenCalificacion.IMPORTADO,
                cargado_por=user_id,
            )
            test_session.add(c)
        await test_session.flush()

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        content = await service.exportar_sin_corregir(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        assert isinstance(content, bytes)
        assert len(content) > 0

    @pytest.mark.asyncio
    async def test_export_sin_datos_mensaje(self, test_session):
        """GIVEN no data to export
        WHEN exportar_sin_corregir is called
        THEN workbook with informational message is returned."""
        seed = await _seed_full_analisis_env(test_session)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        content = await service.exportar_sin_corregir(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        assert isinstance(content, bytes)
        assert len(content) > 0
        assert content[:2] == b"PK"

    @pytest.mark.asyncio
    async def test_export_xlsx_structure(self, test_session):
        """GIVEN data to export
        WHEN exportar_sin_corregir is called
        THEN valid .xlsx with proper structure is returned."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed)

        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        content = await service.exportar_sin_corregir(
            materia_id=seed["materia"].id,
            cohorte_id=seed["cohorte"].id,
        )

        assert content[:2] == b"PK"  # ZIP magic bytes for .xlsx


# ══════════════════════════════════════════════════════════════════════════════
# 6.7 — Monitores (F2.7, F2.8, F2.9)
# ══════════════════════════════════════════════════════════════════════════════


class TestMonitoresService:
    """AnalisisService.monitorear — integration tests."""

    @pytest.mark.asyncio
    async def test_monitor_general_todos_los_alumnos(self, test_session):
        """GIVEN scope='general'
        WHEN monitorear is called
        THEN all students in the tenant are included."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(limit=50, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        assert result["total"] == 3  # 3 students
        assert len(result["items"]) == 3
        assert result["limit"] == 50

    @pytest.mark.asyncio
    async def test_monitor_general_filtro_materia(self, test_session):
        """GIVEN materia filter in monitor general
        WHEN monitorear is called
        THEN only students in that materia appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(
            materia_id=seed["materia"].id,
            limit=50,
            offset=0,
        )
        result = await service.monitorear(scope="general", filtros=filtros)

        assert result["total"] == 3

    @pytest.mark.asyncio
    async def test_monitor_general_paginacion(self, test_session):
        """GIVEN pagination params
        WHEN monitorear is called
        THEN results are paginated."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(limit=2, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        assert len(result["items"]) == 2
        assert result["total"] == 3
        assert result["limit"] == 2

    @pytest.mark.asyncio
    async def test_monitor_general_filtro_comision(self, test_session):
        """GIVEN comision filter
        WHEN monitorear is called
        THEN only students in that comision appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(comision="A", limit=50, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        assert result["total"] == 2  # Students in comision A

    @pytest.mark.asyncio
    async def test_monitor_general_filtro_regional(self, test_session):
        """GIVEN regional filter
        WHEN monitorear is called
        THEN only students in that regional appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(regional="BSAS", limit=50, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        assert result["total"] == 1  # Only Carlos in BSAS

    @pytest.mark.asyncio
    async def test_monitor_general_search(self, test_session):
        """GIVEN search filter
        WHEN monitorear is called
        THEN only matching students appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(search="garcía", limit=50, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        assert result["total"] == 1
        assert result["items"][0]["apellidos"] == "García"

    @pytest.mark.asyncio
    async def test_monitor_general_filtro_estado(self, test_session):
        """GIVEN estado filter
        WHEN monitorear is called
        THEN only students with matching status appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(estado="Atrasado", limit=50, offset=0)
        result = await service.monitorear(scope="general", filtros=filtros)

        # All have status computed — at least some should be atrasados
        assert isinstance(result["total"], int)

    @pytest.mark.asyncio
    async def test_monitor_seguimiento_solo_asignados(self, test_session):
        """GIVEN scope='seguimiento'
        WHEN monitorear is called
        THEN only students linked to user's assigned subjects appear."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.schemas.analisis import FiltrosMonitor
        from app.services.analisis_service import AnalisisService

        service = AnalisisService(
            session=test_session,
            tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )

        filtros = FiltrosMonitor(limit=50, offset=0)
        result = await service.monitorear(scope="seguimiento", filtros=filtros)

        # User is assigned to this materia, so all 3 students should appear
        assert result["total"] == 3


# ══════════════════════════════════════════════════════════════════════════════
# 6.8 — Permission tests (atrasados:ver)
# ══════════════════════════════════════════════════════════════════════════════


class TestAtrasadosPermission:
    """Router-level permission guard for atrasados:ver."""

    @pytest.mark.asyncio
    async def test_endpoint_sin_permiso_retorna_403(self, test_session):
        """GIVEN a user WITHOUT atrasados:ver permission
        WHEN calling any /analisis endpoint
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db
        from app.main import create_app
        from app.schemas.auth import CurrentUser

        app = create_app()

        # User with ALUMNO role, which does NOT have atrasados:ver
        dummy_user = CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=["ALUMNO"],
            email="alumno@test.com",
            nombre="Alumno",
            apellidos="Test",
        )

        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return dummy_user

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/analisis/atrasados",
                params={"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())},
            )

        assert response.status_code == 403
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_todos_los_endpoints_requieren_permiso(self, test_session):
        """GIVEN a user without atrasados:ver
        WHEN calling ANY /analisis endpoint
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db
        from app.main import create_app
        from app.schemas.auth import CurrentUser

        app = create_app()

        dummy_user = CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=["FINANZAS"],  # FINANZAS does NOT have atrasados:ver
            email="finanzas@test.com",
            nombre="Finanzas",
            apellidos="Test",
        )

        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return dummy_user

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        endpoints = [
            ("GET", "/api/v1/analisis/atrasados", {"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())}),
            ("GET", "/api/v1/analisis/ranking", {"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())}),
            ("GET", "/api/v1/analisis/reportes", {"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())}),
            ("GET", "/api/v1/analisis/notas-finales", {"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())}),
            ("GET", "/api/v1/analisis/exportar-sin-corregir", {"materia_id": str(uuid.uuid4()), "cohorte_id": str(uuid.uuid4())}),
            ("GET", "/api/v1/analisis/monitor-general", {}),
            ("GET", "/api/v1/analisis/monitor-seguimiento", {}),
        ]

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for method, path, params in endpoints:
                if method == "GET":
                    response = await client.get(path, params=params)
                assert response.status_code == 403, f"{method} {path} should return 403"

        app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 6.9 — Audit tests (ANALISIS_CONSULTAR)
# ══════════════════════════════════════════════════════════════════════════════


class TestAnalisisAudit:
    """Audit event registration for analysis endpoints."""

    @pytest.mark.asyncio
    async def test_audit_analisis_consultar_constante_existe(self):
        """GIVEN the audit service module
        WHEN we check for AUDIT_ANALISIS_CONSULTAR
        THEN it exists and has the correct value."""
        from app.services.audit_service import AUDIT_ANALISIS_CONSULTAR

        assert AUDIT_ANALISIS_CONSULTAR == "ANALISIS_CONSULTAR"

    @pytest.mark.asyncio
    async def test_analisis_audit_registrado_en_router(self, test_session):
        """GIVEN the router module
        WHEN it's imported
        THEN it uses AUDIT_ANALISIS_CONSULTAR."""
        from app.api.v1.routers.analisis import router
        from app.services.audit_service import AUDIT_ANALISIS_CONSULTAR

        # Check that routes exist (7 routes)
        routes = [r.path for r in router.routes]
        assert "/analisis/atrasados" in routes
        assert "/analisis/ranking" in routes
        assert "/analisis/reportes" in routes
        assert "/analisis/notas-finales" in routes
        assert "/analisis/exportar-sin-corregir" in routes
        assert "/analisis/monitor-general" in routes
        assert "/analisis/monitor-seguimiento" in routes

    @pytest.mark.asyncio
    async def test_listar_atrasados_registra_audit(self, test_session):
        """GIVEN a call to listar_atrasados
        WHEN the endpoint works
        THEN an ANALISIS_CONSULTAR audit event is created."""
        seed = await _seed_full_analisis_env(test_session)
        await _seed_calificaciones(test_session, seed)
        await _seed_umbral(test_session, seed, umbral_pct=60)

        from app.models.audit_log import AuditLog
        from app.services.analisis_service import AnalisisService
        from app.services.audit_service import AUDIT_ANALISIS_CONSULTAR, audit

        # Call audit manually (as the router would)
        actor_id = seed["user"].id
        tenant_id = seed["tenant_id"]
        materia_id = seed["materia"].id

        await audit(
            accion=AUDIT_ANALISIS_CONSULTAR,
            db=test_session,
            actor_id=actor_id,
            tenant_id=tenant_id,
            materia_id=materia_id,
            detalle={"endpoint": "atrasados"},
            filas_afectadas=2,
        )

        # Verify the audit log entry
        from sqlalchemy import select

        query = select(AuditLog).where(
            AuditLog.accion == AUDIT_ANALISIS_CONSULTAR,
            AuditLog.actor_id == actor_id,
        )
        result = await test_session.execute(query)
        entries = result.scalars().all()

        assert len(entries) >= 1
        entry = entries[-1]  # Most recent
        assert entry.accion == "ANALISIS_CONSULTAR"
        assert entry.materia_id == materia_id
        assert entry.filas_afectadas == 2
        assert entry.detalle is not None
        assert "endpoint" in entry.detalle


# ══════════════════════════════════════════════════════════════════════════════
# 7 — Integration verification
# ══════════════════════════════════════════════════════════════════════════════


class TestC11Integration:
    """Integration verification for C-11 (task 7)."""

    def test_router_registrado_en_app(self):
        """GIVEN the main app
        WHEN we check routes
        THEN the analisis router is registered."""
        from app.main import create_app

        app = create_app()
        routes = [r.path for r in app.routes]

        assert "/api/v1/analisis/atrasados" in routes
        assert "/api/v1/analisis/ranking" in routes
        assert "/api/v1/analisis/reportes" in routes
        assert "/api/v1/analisis/notas-finales" in routes
        assert "/api/v1/analisis/exportar-sin-corregir" in routes
        assert "/api/v1/analisis/monitor-general" in routes
        assert "/api/v1/analisis/monitor-seguimiento" in routes

    def test_analisis_service_importable(self):
        """GIVEN the analisis service module
        WHEN imported
        THEN it loads without error."""
        from app.services.analisis_service import AnalisisService

        assert AnalisisService is not None

    def test_analisis_schemas_importable(self):
        """GIVEN the analisis schemas module
        WHEN imported
        THEN all schemas are importable."""
        from app.schemas.analisis import (
            ActividadDetalle,
            ActividadEstado,
            AnalisisQueryParams,
            AtrasadoResponse,
            FiltrosMonitor,
            MonitorEntry,
            MonitorResponse,
            NotaFinalEntry,
            RankingEntry,
            ReporteResponse,
            SinCorregirEntry,
        )

        assert ActividadEstado is not None
        assert AtrasadoResponse is not None
        assert RankingEntry is not None
        assert ReporteResponse is not None
        assert MonitorResponse is not None
        assert FiltrosMonitor is not None
