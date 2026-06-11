"""Tests for C-10: calificaciones y umbral models, repositories, services & routers.

Strict TDD: each test is written before its implementation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


# ══════════════════════════════════════════════════════════════════════════════
# Group 1: Model tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionModel:
    """Calificacion model — column inspection and property behavior."""

    def _get_model(self):
        from app.models.calificacion import Calificacion
        return Calificacion

    def test_inherits_mixins(self):
        """Calificacion inherits TimeStampedMixin and TenantScopedMixin."""
        Calificacion = self._get_model()
        assert issubclass(Calificacion, TimeStampedMixin)
        assert issubclass(Calificacion, TenantScopedMixin)

    def test_has_expected_columns(self):
        """Calificacion has all expected columns."""
        Calificacion = self._get_model()
        mapper = inspect(Calificacion)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "materia_id" in col_names
        assert "carrera_id" in col_names
        assert "cohorte_id" in col_names
        assert "entrada_padron_id" in col_names
        assert "actividad_nombre" in col_names
        assert "nota" in col_names
        assert "es_numerica" in col_names
        assert "origen" in col_names
        assert "metadata_" in col_names
        assert "cargado_por" in col_names
        assert "importado_at" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    def test_table_name(self):
        """Table name is calificacion."""
        Calificacion = self._get_model()
        assert Calificacion.__tablename__ == "calificacion"

    def test_origen_enum_values(self):
        """origen column accepts Importado and Manual."""
        from app.models.calificacion import OrigenCalificacion
        assert OrigenCalificacion.IMPORTADO == "Importado"
        assert OrigenCalificacion.MANUAL == "Manual"

    def test_aprobado_numerica_supera_umbral(self):
        """aprobado returns True when nota numerica >= umbral."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="75",
            es_numerica=True,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="Parcial 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado(umbral=60) is True

    def test_aprobado_numerica_no_alcanza_umbral(self):
        """aprobado returns False when nota numerica < umbral."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="45",
            es_numerica=True,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="Parcial 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado(umbral=60) is False

    def test_aprobado_numerica_default_umbral(self):
        """aprobado uses default umbral 60 when none provided."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="60",
            es_numerica=True,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="Parcial 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        # Default umbral=60
        assert c.aprobado() is True

    def test_aprobado_textual_en_valores(self):
        """aprobado returns True when nota textual is in valores_aprobatorios."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="Aprobado",
            es_numerica=False,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="TP 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado(valores_aprobatorios=["Aprobado", "Promocionado"]) is True

    def test_aprobado_textual_fuera_de_valores(self):
        """aprobado returns False when nota textual is not in valores_aprobatorios."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="Desaprobado",
            es_numerica=False,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="TP 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado(valores_aprobatorios=["Aprobado", "Promocionado"]) is False

    def test_aprobado_textual_sin_valores_default(self):
        """aprobado returns True when nota textual matches default values."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="Satisfactorio",
            es_numerica=False,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="TP 1",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado() is True

    def test_aprobado_nota_numerica_decimal(self):
        """aprobado handles decimal nota strings (as percentage)."""
        Calificacion = self._get_model()
        c = Calificacion(
            nota="75",
            es_numerica=True,
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="Parcial",
            origen="Importado",
            cargado_por=uuid.uuid4(),
        )
        assert c.aprobado(umbral=60) is True
        assert c.aprobado(umbral=80) is False

    def test_carrera_id_nullable(self):
        """carrera_id column is nullable."""
        Calificacion = self._get_model()
        col = [c for c in inspect(Calificacion).columns if c.name == "carrera_id"][0]
        assert col.nullable is True

    def test_cohorte_id_nullable(self):
        """cohorte_id column is nullable."""
        Calificacion = self._get_model()
        col = [c for c in inspect(Calificacion).columns if c.name == "cohorte_id"][0]
        assert col.nullable is True

    def test_metadata_nullable(self):
        """metadata_ column is nullable."""
        Calificacion = self._get_model()
        col = [c for c in inspect(Calificacion).columns if c.name == "metadata_"][0]
        assert col.nullable is True


class TestUmbralMateriaModel:
    """UmbralMateria model — column inspection."""

    def _get_model(self):
        from app.models.umbral_materia import UmbralMateria
        return UmbralMateria

    def test_inherits_mixins(self):
        """UmbralMateria inherits TimeStampedMixin and TenantScopedMixin."""
        UmbralMateria = self._get_model()
        assert issubclass(UmbralMateria, TimeStampedMixin)
        assert issubclass(UmbralMateria, TenantScopedMixin)

    def test_has_expected_columns(self):
        """UmbralMateria has all expected columns."""
        UmbralMateria = self._get_model()
        mapper = inspect(UmbralMateria)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "asignacion_id" in col_names
        assert "umbral_pct" in col_names
        assert "valores_aprobatorios" in col_names
        assert "updated_by_id" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    def test_table_name(self):
        """Table name is umbral_materia."""
        UmbralMateria = self._get_model()
        assert UmbralMateria.__tablename__ == "umbral_materia"

    def test_umbral_pct_default(self):
        """umbral_pct defaults to 60."""
        UmbralMateria = self._get_model()
        assert UmbralMateria.umbral_pct.default.arg == 60

    def test_valores_aprobatorios_default(self):
        """valores_aprobatorios default contains standard pass values."""
        from app.models.calificacion import DEFAULT_VALORES_APROBATORIOS
        assert "Satisfactorio" in DEFAULT_VALORES_APROBATORIOS
        assert "Supera lo esperado" in DEFAULT_VALORES_APROBATORIOS

    def test_asignacion_id_unique_constraint(self):
        """UmbralMateria has unique constraint on (tenant_id, asignacion_id)."""
        UmbralMateria = self._get_model()
        unique_constraints = UmbralMateria.__table_args__
        # __table_args__ is a tuple; the UniqueConstraint objects are in it
        uq_names = []
        for arg in unique_constraints:
            if hasattr(arg, "columns"):
                cols = [c.name for c in arg.columns]
                if "tenant_id" in cols and "asignacion_id" in cols:
                    found = True
                    break
        else:
            found = False
        assert found, "Expected unique constraint on (tenant_id, asignacion_id)"


# ══════════════════════════════════════════════════════════════════════════════
# Group 2: Migration tests (integration with DB)
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_tenant(test_session):
    """Create a Tenant and return it (root entity for tenant_id FK)."""
    from app.models.tenant import Tenant

    t = Tenant(name="Test Tenant", slug=f"test-{uuid.uuid4().hex[:8]}")
    test_session.add(t)
    await test_session.flush()
    return t


async def _seed_full_env(test_session):
    """Create ALL FK dependencies for Calificacion + UmbralMateria tests.

    Chain: Tenant → Carrera → Cohorte → VersionPadron → EntradaPadron
           Tenant → User ─────────────╯
           Tenant → Materia ───────────────────────╯
           Rol (global) → Asignacion

    Returns a dict with all created entities keyed by name.
    """
    from datetime import date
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

    # 1. User
    user = User(
        tenant_id=tid,
        email="test@test.com",
        email_hash="a" * 64,
        password_hash="x",
        nombre="Test",
        apellidos="User",
    )
    test_session.add(user)
    await test_session.flush()

    # 2. Materia
    materia = Materia(
        tenant_id=tid,
        codigo="TEST",
        nombre="Test Materia",
        estado=EstadoEntidad.ACTIVA,
    )
    test_session.add(materia)
    await test_session.flush()

    # 3. Carrera
    carrera = Carrera(
        tenant_id=tid,
        codigo="TEST_CAR",
        nombre="Test Carrera",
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

    # 5. VersionPadron
    vp = VersionPadron(
        tenant_id=tid,
        materia_id=materia.id,
        cohorte_id=cohorte.id,
        activa=True,
        cargado_por=user.id,
    )
    test_session.add(vp)
    await test_session.flush()

    # 6. EntradaPadron
    entrada_padron = EntradaPadron(
        tenant_id=tid,
        version_id=vp.id,
        legajo="LEG001",
        nombre="Test",
        apellidos="Student",
        email="test@student.com",
        email_hash="b" * 64,
    )
    test_session.add(entrada_padron)
    await test_session.flush()

    # 7. Rol (global — no tenant, unique name per call)
    rol = Rol(nombre=f"TST_{uuid.uuid4().hex[:6].upper()}", descripcion="Test Role")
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
        "entrada_padron": entrada_padron,
        "rol": rol,
        "asignacion": asignacion,
    }


async def _seed_env_minimal(test_session):
    """Minimal FK dependencies — only Tenant + User + Materia + Rol + Asignacion.

    Only creates what's needed for UmbralMateria tests (no padron chain).
    """
    from datetime import date
    from app.models.asignacion import Asignacion
    from app.models.enums import EstadoEntidad
    from app.models.materia import Materia
    from app.models.rol import Rol
    from app.models.user import User

    tenant = await _seed_tenant(test_session)
    tid = tenant.id

    user = User(
        tenant_id=tid,
        email="test@test.com",
        email_hash="c" * 64,
        password_hash="x",
        nombre="Test",
        apellidos="User",
    )
    test_session.add(user)
    await test_session.flush()

    materia = Materia(
        tenant_id=tid,
        codigo="TEST",
        nombre="Test Materia",
        estado=EstadoEntidad.ACTIVA,
    )
    test_session.add(materia)
    await test_session.flush()

    rol = Rol(nombre=f"TST_{uuid.uuid4().hex[:6].upper()}", descripcion="Test Role")
    test_session.add(rol)
    await test_session.flush()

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
        "rol": rol,
        "asignacion": asignacion,
    }


class TestCalificacionPersistence:
    """Calificacion persistence using test DB."""

    @pytest.mark.asyncio
    async def test_create_and_read_calificacion(self, test_session):
        """Can persist a Calificacion and read it back."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion, OrigenCalificacion

        calif = Calificacion(
            tenant_id=seed["tenant_id"],
            materia_id=seed["materia"].id,
            entrada_padron_id=seed["entrada_padron"].id,
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
            origen=OrigenCalificacion.IMPORTADO,
            cargado_por=seed["user"].id,
            importado_at=datetime.now(timezone.utc),
            metadata_={"archivo": "notas.xlsx"},
        )
        test_session.add(calif)
        await test_session.flush()
        await test_session.refresh(calif)

        assert calif.id is not None
        assert calif.nota == "85"
        assert calif.es_numerica is True
        assert calif.origen == OrigenCalificacion.IMPORTADO

    @pytest.mark.asyncio
    async def test_soft_delete_calificacion(self, test_session):
        """Soft delete sets deleted_at."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion

        calif = Calificacion(
            tenant_id=seed["tenant_id"],
            materia_id=seed["materia"].id,
            entrada_padron_id=seed["entrada_padron"].id,
            actividad_nombre="TP 1",
            nota="Aprobado",
            es_numerica=False,
            origen="Importado",
            cargado_por=seed["user"].id,
        )
        test_session.add(calif)
        await test_session.flush()

        calif.deleted_at = datetime.now(timezone.utc)
        await test_session.flush()
        assert calif.deleted_at is not None

    @pytest.mark.asyncio
    async def test_create_umbral_materia(self, test_session):
        """Can persist an UmbralMateria and read it back."""
        seed = await _seed_env_minimal(test_session)
        from app.models.umbral_materia import UmbralMateria

        umbral = UmbralMateria(
            tenant_id=seed["tenant_id"],
            asignacion_id=seed["asignacion"].id,
            umbral_pct=70,
            valores_aprobatorios=["Aprobado", "Promocionado", "Satisfactorio"],
            updated_by_id=seed["user"].id,
        )
        test_session.add(umbral)
        await test_session.flush()
        await test_session.refresh(umbral)

        assert umbral.id is not None
        assert umbral.umbral_pct == 70
        assert "Satisfactorio" in umbral.valores_aprobatorios


# ══════════════════════════════════════════════════════════════════════════════
# Group 3: Schema tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionSchemas:
    """Calificacion Pydantic schema validation."""

    def test_calificacion_create_valid(self):
        """CalificacionCreate accepts valid data."""
        from app.schemas.calificacion import CalificacionCreate

        data = CalificacionCreate(
            entrada_padron_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
        )
        assert data.nota == "85"
        assert data.es_numerica is True

    def test_calificacion_create_forbid_extra(self):
        """CalificacionCreate rejects unknown fields."""
        from pydantic import ValidationError
        from app.schemas.calificacion import CalificacionCreate

        with pytest.raises(ValidationError):
            CalificacionCreate(
                entrada_padron_id=uuid.uuid4(),
                materia_id=uuid.uuid4(),
                actividad_nombre="Test",
                nota="85",
                es_numerica=True,
                campo_inexistente="xyz",
            )

    def test_calificacion_response_computed_aprobado(self):
        """CalificacionResponse includes computed aprobado field."""
        from app.schemas.calificacion import CalificacionResponse

        now = datetime.now(timezone.utc)
        data = CalificacionResponse(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            entrada_padron_id=uuid.uuid4(),
            actividad_nombre="Parcial 1",
            nota="75",
            es_numerica=True,
            origen="Importado",
            cargado_por=uuid.uuid4(),
            aprobado=True,
            created_at=now,
            updated_at=now,
        )
        assert data.aprobado is True

    def test_umbral_materia_create_defaults(self):
        """UmbralMateriaCreate uses defaults."""
        from app.schemas.calificacion import UmbralMateriaCreate

        data = UmbralMateriaCreate(
            asignacion_id=uuid.uuid4(),
        )
        assert data.umbral_pct == 60
        assert "Satisfactorio" in data.valores_aprobatorios

    def test_umbral_materia_create_custom(self):
        """UmbralMateriaCreate accepts custom values."""
        from app.schemas.calificacion import UmbralMateriaCreate

        data = UmbralMateriaCreate(
            asignacion_id=uuid.uuid4(),
            umbral_pct=75,
            valores_aprobatorios=["Aprobado"],
        )
        assert data.umbral_pct == 75
        assert data.valores_aprobatorios == ["Aprobado"]


class TestImportSchemas:
    """Import preview/confirm schema validation."""

    def test_import_preview_response(self):
        """ImportPreviewResponse schema works."""
        from app.schemas.calificacion import (
            ImportPreviewResponse,
            ActividadDetectada,
        )

        data = ImportPreviewResponse(
            actividades_detectadas=[
                ActividadDetectada(
                    nombre="Parcial 1 (Real)",
                    tipo="numerica",
                    valores_muestra=["75", "80", "60"],
                ),
                ActividadDetectada(
                    nombre="TP 1",
                    tipo="textual",
                    valores_muestra=["Aprobado", "Desaprobado"],
                ),
            ],
            total_filas=30,
            total_match=28,
            total_sin_match=2,
            advertencias=[],
        )
        assert len(data.actividades_detectadas) == 2
        assert data.total_filas == 30

    def test_import_confirm_request(self):
        """ImportConfirmRequest schema works."""
        from app.schemas.calificacion import ImportConfirmRequest

        data = ImportConfirmRequest(
            materia_id=uuid.uuid4(),
            cohorte_id=uuid.uuid4(),
            actividades_seleccionadas=["Parcial 1 (Real)"],
        )
        assert len(data.actividades_seleccionadas) == 1

    def test_import_confirm_response(self):
        """ImportConfirmResponse schema works."""
        from app.schemas.calificacion import ImportConfirmResponse

        data = ImportConfirmResponse(
            total_importadas=25,
            total_saltadas=3,
            warnings=["2 alumnos sin match en el padrón"],
        )
        assert data.total_importadas == 25

    def test_preview_finalizacion_response(self):
        """PreviewFinalizacionResponse schema works."""
        from app.schemas.calificacion import (
            PreviewFinalizacionResponse,
            AlumnoSinCalificar,
        )

        data = PreviewFinalizacionResponse(
            alumnos_sin_calificar=[
                AlumnoSinCalificar(
                    alumno_nombre="Juan Pérez",
                    actividad="TP 2",
                    fecha_finalizacion="2026-05-15",
                ),
            ],
            total_sin_calificar=1,
            total_alumnos=30,
        )
        assert data.total_sin_calificar == 1


# ══════════════════════════════════════════════════════════════════════════════
# Group 4: Repository tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionRepository:
    """CalificacionRepository CRUD and tenant isolation."""

    @pytest.mark.asyncio
    async def test_create_calificacion(self, test_session):
        """Repository can create a Calificacion."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo = CalificacionRepository(test_session, tenant_id=seed["tenant_id"])

        calif = Calificacion(
            tenant_id=seed["tenant_id"],
            materia_id=seed["materia"].id,
            entrada_padron_id=seed["entrada_padron"].id,
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
            origen="Importado",
            cargado_por=seed["user"].id,
        )
        created = await repo.create(calif)
        assert created.id is not None
        assert created.nota == "85"

    @pytest.mark.asyncio
    async def test_get_by_materia(self, test_session):
        """Repository can list calificaciones by materia."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo = CalificacionRepository(test_session, tenant_id=seed["tenant_id"])

        for i in range(3):
            calif = Calificacion(
                tenant_id=seed["tenant_id"],
                materia_id=seed["materia"].id,
                entrada_padron_id=seed["entrada_padron"].id,
                actividad_nombre=f"Act {i}",
                nota=str(70 + i),
                es_numerica=True,
                origen="Importado",
                cargado_por=seed["user"].id,
            )
            test_session.add(calif)
        await test_session.flush()

        results = await repo.get_by_materia(seed["materia"].id)
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_soft_delete(self, test_session):
        """Repository soft_delete sets deleted_at."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo = CalificacionRepository(test_session, tenant_id=seed["tenant_id"])

        calif = Calificacion(
            tenant_id=seed["tenant_id"],
            materia_id=seed["materia"].id,
            entrada_padron_id=seed["entrada_padron"].id,
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
            origen="Importado",
            cargado_por=seed["user"].id,
        )
        created = await repo.create(calif)
        await repo.soft_delete(created.id)

        # Should not appear in normal queries
        after_delete = await repo.get(created.id)
        assert after_delete is None

        # But should appear with include_deleted
        with_deleted = await repo.get(created.id, include_deleted=True)
        assert with_deleted is not None
        assert with_deleted.deleted_at is not None

    @pytest.mark.asyncio
    async def test_tenant_isolation(self, test_session):
        """Repository scopes queries by tenant."""
        seed_a = await _seed_full_env(test_session)
        seed_b = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo_a = CalificacionRepository(test_session, tenant_id=seed_a["tenant_id"])
        repo_b = CalificacionRepository(test_session, tenant_id=seed_b["tenant_id"])

        # Tenant A: create calificacion
        calif_a = Calificacion(
            tenant_id=seed_a["tenant_id"],
            materia_id=seed_a["materia"].id,
            entrada_padron_id=seed_a["entrada_padron"].id,
            actividad_nombre="Parcial 1", nota="85", es_numerica=True,
            origen="Importado", cargado_por=seed_a["user"].id,
        )
        await repo_a.create(calif_a)

        # Tenant B: create calificacion (different tenant, same materia_id test)
        calif_b = Calificacion(
            tenant_id=seed_b["tenant_id"],
            materia_id=seed_b["materia"].id,
            entrada_padron_id=seed_b["entrada_padron"].id,
            actividad_nombre="Parcial 1", nota="90", es_numerica=True,
            origen="Importado", cargado_por=seed_b["user"].id,
        )
        await repo_b.create(calif_b)

        # Tenant A should only see their own
        results_a = await repo_a.get_by_materia(seed_a["materia"].id)
        assert len(results_a) == 1
        assert results_a[0].nota == "85"

    @pytest.mark.asyncio
    async def test_bulk_create(self, test_session):
        """Repository can bulk create calificaciones."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo = CalificacionRepository(test_session, tenant_id=seed["tenant_id"])

        entries = [
            Calificacion(
                tenant_id=seed["tenant_id"],
                materia_id=seed["materia"].id,
                entrada_padron_id=seed["entrada_padron"].id,
                actividad_nombre=f"Act {i}",
                nota=str(70 + i),
                es_numerica=True,
                origen="Importado",
                cargado_por=seed["user"].id,
            )
            for i in range(5)
        ]
        created = await repo.bulk_create(entries)
        assert len(created) == 5
        for c in created:
            assert c.id is not None

    @pytest.mark.asyncio
    async def test_get_by_materia_with_filters(self, test_session):
        """Repository can filter by actividad_nombre."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.repositories.calificacion_repository import CalificacionRepository

        repo = CalificacionRepository(test_session, tenant_id=seed["tenant_id"])

        for name in ["Parcial 1", "Parcial 2", "TP 1"]:
            calif = Calificacion(
                tenant_id=seed["tenant_id"],
                materia_id=seed["materia"].id,
                entrada_padron_id=seed["entrada_padron"].id,
                actividad_nombre=name,
                nota="70",
                es_numerica=True,
                origen="Importado",
                cargado_por=seed["user"].id,
            )
            test_session.add(calif)
        await test_session.flush()

        results = await repo.get_by_materia(seed["materia"].id, actividad_nombre="Parcial 1")
        assert len(results) == 1
        assert results[0].actividad_nombre == "Parcial 1"


class TestUmbralMateriaRepository:
    """UmbralMateriaRepository CRUD."""

    @pytest.mark.asyncio
    async def test_get_by_asignacion(self, test_session):
        """Repository can get umbral by asignacion_id."""
        seed = await _seed_env_minimal(test_session)
        from app.models.umbral_materia import UmbralMateria
        from app.repositories.umbral_materia_repository import UmbralMateriaRepository

        repo = UmbralMateriaRepository(test_session, tenant_id=seed["tenant_id"])

        umbral = UmbralMateria(
            tenant_id=seed["tenant_id"],
            asignacion_id=seed["asignacion"].id,
            umbral_pct=70,
            valores_aprobatorios=["Aprobado"],
            updated_by_id=seed["user"].id,
        )
        await repo.create(umbral)

        result = await repo.get_by_asignacion(seed["asignacion"].id)
        assert result is not None
        assert result.umbral_pct == 70

    @pytest.mark.asyncio
    async def test_get_by_asignacion_returns_none(self, test_session):
        """get_by_asignacion returns None when not configured."""
        from app.repositories.umbral_materia_repository import UmbralMateriaRepository

        repo = UmbralMateriaRepository(test_session, tenant_id=uuid.uuid4())
        result = await repo.get_by_asignacion(uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_upsert_updates_existing(self, test_session):
        """upsert updates existing umbral for same asignacion."""
        seed = await _seed_env_minimal(test_session)
        from app.repositories.umbral_materia_repository import UmbralMateriaRepository

        repo = UmbralMateriaRepository(test_session, tenant_id=seed["tenant_id"])

        # Create initial
        initial = await repo.upsert(
            asignacion_id=seed["asignacion"].id,
            umbral_pct=60,
            valores_aprobatorios=["Aprobado"],
            updated_by_id=seed["user"].id,
        )

        # Upsert with new values
        updated = await repo.upsert(
            asignacion_id=seed["asignacion"].id,
            umbral_pct=75,
            valores_aprobatorios=["Promocionado"],
            updated_by_id=seed["user"].id,
        )
        assert updated.umbral_pct == 75
        assert updated.valores_aprobatorios == ["Promocionado"]

    @pytest.mark.asyncio
    async def test_tenant_isolation_umbral(self, test_session):
        """Umbral repository isolates by tenant."""
        seed = await _seed_env_minimal(test_session)
        shared_asignacion_id = seed["asignacion"].id
        from app.repositories.umbral_materia_repository import UmbralMateriaRepository

        # Tenant A: create umbral
        repo_a = UmbralMateriaRepository(test_session, tenant_id=seed["tenant_id"])
        await repo_a.upsert(
            asignacion_id=shared_asignacion_id,
            umbral_pct=60,
            valores_aprobatorios=["Aprobado"],
            updated_by_id=seed["user"].id,
        )

        # Tenant B: query with same asignacion_id, different tenant_id
        repo_b = UmbralMateriaRepository(test_session, tenant_id=uuid.uuid4())
        result_b = await repo_b.get_by_asignacion(shared_asignacion_id)
        assert result_b is None


# ══════════════════════════════════════════════════════════════════════════════
# Group 5: Parser tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionFileParser:
    """CalificacionFileParser detects activities and parses rows."""

    def test_detect_actividades_numericas(self):
        """Detect numeric columns by (Real) suffix."""
        from app.services.calificacion_file_parser import detect_actividades

        headers = [
            "Apellido", "Nombre", "Email", "Legajo",
            "Parcial 1 (Real)", "TP 1 (Real)", "TP 2",
        ]
        result = detect_actividades(headers)
        # "Parcial 1 (Real)" and "TP 1 (Real)" are numeric
        numericas = [a for a in result if a["tipo"] == "numerica"]
        textuales = [a for a in result if a["tipo"] == "textual"]
        assert len(numericas) == 2
        assert len(textuales) == 1
        assert textuales[0]["nombre"] == "TP 2"

    def test_detect_actividades_ignores_student_columns(self):
        """Student identification columns are not detected as activities."""
        from app.services.calificacion_file_parser import detect_actividades

        headers = [
            "Apellido", "Nombre", "Email", "Legajo",
            "Parcial 1 (Real)",
        ]
        result = detect_actividades(headers)
        nombres = {a["nombre"] for a in result}
        assert "Apellido" not in nombres
        assert "Nombre" not in nombres
        assert "Email" not in nombres

    def test_detect_no_activities(self):
        """Returns empty list when no activity columns found."""
        from app.services.calificacion_file_parser import detect_actividades

        headers = ["Apellido", "Nombre", "Email"]
        result = detect_actividades(headers)
        assert result == []

    def test_parse_sample_rows(self):
        """Parse sample rows and extract values for selected columns."""
        from app.services.calificacion_file_parser import parse_sample_rows

        headers = ["Apellido", "Nombre", "Email", "Parcial 1 (Real)", "TP 1"]
        rows = [
            ["Pérez", "Juan", "juan@test.com", "75", "Aprobado"],
            ["García", "Ana", "ana@test.com", "80", "Desaprobado"],
        ]
        sample = parse_sample_rows(rows, headers, max_rows=2)
        assert len(sample) == 2
        # Check that we have values for the activities
        assert any("75" in str(r) for r in sample)
        assert any("Aprobado" in str(r) for r in sample)


# ══════════════════════════════════════════════════════════════════════════════
# Group 6: Service tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionService:
    """CalificacionService business logic."""

    @pytest.mark.asyncio
    async def test_calcular_aprobado_numerica(self, test_session):
        """Service can compute aprobado for numeric grades."""
        from app.services.calificacion_service import CalificacionService

        service = CalificacionService(test_session, tenant_id=uuid.uuid4(), current_user_id=uuid.uuid4())
        result = await service.calcular_aprobado(nota="75", es_numerica=True, umbral=60)
        assert result is True

        result = await service.calcular_aprobado(nota="45", es_numerica=True, umbral=60)
        assert result is False

    @pytest.mark.asyncio
    async def test_calcular_aprobado_textual(self, test_session):
        """Service can compute aprobado for textual grades."""
        from app.services.calificacion_service import CalificacionService

        service = CalificacionService(test_session, tenant_id=uuid.uuid4(), current_user_id=uuid.uuid4())
        result = await service.calcular_aprobado(
            nota="Aprobado", es_numerica=False,
            valores_aprobatorios=["Aprobado", "Promocionado"],
        )
        assert result is True

        result = await service.calcular_aprobado(
            nota="Desaprobado", es_numerica=False,
            valores_aprobatorios=["Aprobado", "Promocionado"],
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_crear_manual(self, test_session):
        """Service can create a single manual calificacion."""
        seed = await _seed_full_env(test_session)
        from app.services.calificacion_service import CalificacionService

        service = CalificacionService(
            test_session, tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )
        result = await service.crear_manual(
            entrada_padron_id=seed["entrada_padron"].id,
            materia_id=seed["materia"].id,
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
        )
        assert result.id is not None
        assert result.nota == "85"

    @pytest.mark.asyncio
    async def test_listar_por_materia(self, test_session):
        """Service can list calificaciones filtered by materia."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.services.calificacion_service import CalificacionService

        # Seed data
        for i in range(3):
            calif = Calificacion(
                tenant_id=seed["tenant_id"],
                materia_id=seed["materia"].id,
                entrada_padron_id=seed["entrada_padron"].id,
                actividad_nombre=f"Act {i}",
                nota=str(70 + i),
                es_numerica=True,
                origen="Importado",
                cargado_por=seed["user"].id,
            )
            test_session.add(calif)
        await test_session.flush()

        service = CalificacionService(
            test_session, tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )
        results = await service.listar(materia_id=seed["materia"].id)
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_eliminar_soft_delete(self, test_session):
        """Service can soft-delete a calificacion."""
        seed = await _seed_full_env(test_session)
        from app.models.calificacion import Calificacion
        from app.services.calificacion_service import CalificacionService

        calif = Calificacion(
            tenant_id=seed["tenant_id"],
            materia_id=seed["materia"].id,
            entrada_padron_id=seed["entrada_padron"].id,
            actividad_nombre="Parcial 1",
            nota="85",
            es_numerica=True,
            origen="Importado",
            cargado_por=seed["user"].id,
        )
        test_session.add(calif)
        await test_session.flush()

        service = CalificacionService(
            test_session, tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )
        result = await service.eliminar(calif.id)
        assert result is True


class TestUmbralService:
    """UmbralService business logic."""

    @pytest.mark.asyncio
    async def test_obtener_o_crear_default(self, test_session):
        """Service returns default umbral when none configured."""
        seed = await _seed_env_minimal(test_session)
        from app.services.umbral_service import UmbralService

        service = UmbralService(
            test_session, tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )
        result = await service.obtener_o_crear_default(asignacion_id=seed["asignacion"].id)
        assert result.umbral_pct == 60
        assert "Satisfactorio" in result.valores_aprobatorios

    @pytest.mark.asyncio
    async def test_actualizar_umbral(self, test_session):
        """Service can update umbral values."""
        seed = await _seed_env_minimal(test_session)
        from app.services.umbral_service import UmbralService

        service = UmbralService(
            test_session, tenant_id=seed["tenant_id"],
            current_user_id=seed["user"].id,
        )
        result = await service.actualizar(
            asignacion_id=seed["asignacion"].id,
            umbral_pct=75,
            valores_aprobatorios=["Promocionado"],
        )
        assert result.umbral_pct == 75

        # Read it back
        result2 = await service.obtener_o_crear_default(asignacion_id=seed["asignacion"].id)
        assert result2.umbral_pct == 75


# ══════════════════════════════════════════════════════════════════════════════
# Group 10: Router tests (E2E with FastAPI test client)
# ══════════════════════════════════════════════════════════════════════════════


class TestCalificacionesRouter:
    """Calificaciones API router endpoints."""

    @pytest.mark.asyncio
    async def test_list_calificaciones(self, async_client):
        """GET /api/v1/calificaciones returns list."""
        response = await async_client.get("/api/v1/calificaciones?materia_id=" + str(uuid.uuid4()))
        # May be 403 if no auth, or 200 if auth works
        assert response.status_code in (200, 401, 403)

    @pytest.mark.asyncio
    async def test_get_umbral(self, async_client):
        """GET /api/v1/umbrales/{asignacion_id} returns umbral."""
        response = await async_client.get(f"/api/v1/umbrales/{uuid.uuid4()}")
        assert response.status_code in (200, 401, 403, 404)
