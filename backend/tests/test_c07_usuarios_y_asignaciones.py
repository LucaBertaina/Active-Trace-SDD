"""Tests for C-07: usuarios y asignaciones — models, services, GAP-1/GAP-2.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Tests that interact with the database are marked ``@pytest.mark.requires_db``
and require a running PostgreSQL instance (see ``tests/conftest.py``).
"""

import uuid
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

# Import models so Base.metadata registers tables for DDL setup
from app.models.user import User  # noqa: F401, E402
from app.models.rol import Rol  # noqa: F401, E402
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402
from app.models.asignacion import Asignacion  # noqa: F401, E402


# ══════════════════════════════════════════════════════════════════════════════
# 8.1 — Model tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoUsuarioEnum:
    """Suite: EstadoUsuario enum."""

    def test_enum_values(self):
        """GIVEN the EstadoUsuario enum
        THEN it has ACTIVO and INACTIVO values."""
        from app.models.enums import EstadoUsuario

        assert EstadoUsuario.ACTIVO.value == "ACTIVO"
        assert EstadoUsuario.INACTIVO.value == "INACTIVO"

    def test_enum_is_str_enum(self):
        """GIVEN EstadoUsuario
        THEN it inherits from str and enum."""
        from app.models.enums import EstadoUsuario

        assert issubclass(EstadoUsuario, str)


class TestUserPIIFields:
    """Suite: User model PII fields."""

    def test_user_has_pii_columns(self):
        """GIVEN the User model
        WHEN its columns are inspected
        THEN it has the new PII and business fields."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.user import User

        mapper = sa_inspect(User)
        col_names = {c.name for c in mapper.columns}

        # PII fields
        assert "dni" in col_names
        assert "cuil" in col_names
        assert "cbu" in col_names
        assert "alias_cbu" in col_names
        # Business fields
        assert "banco" in col_names
        assert "regional" in col_names
        assert "legajo" in col_names
        assert "legajo_profesional" in col_names
        assert "facturador" in col_names
        # Estado enum
        assert "estado" in col_names

    def test_user_new_fields_nullable(self):
        """GIVEN the User model
        THEN PII fields are nullable."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.user import User

        mapper = sa_inspect(User)
        columns = {c.name: c for c in mapper.columns}

        assert columns["dni"].nullable is True
        assert columns["cuil"].nullable is True
        assert columns["cbu"].nullable is True
        assert columns["alias_cbu"].nullable is True
        assert columns["banco"].nullable is True
        assert columns["regional"].nullable is True
        assert columns["legajo"].nullable is True
        assert columns["legajo_profesional"].nullable is True

    def test_user_estado_not_nullable(self):
        """GIVEN the User model
        THEN estado is NOT nullable (has default)."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.user import User

        mapper = sa_inspect(User)
        columns = {c.name: c for c in mapper.columns}

        assert columns["estado"].nullable is False

    def test_user_estado_has_server_default(self):
        """GIVEN the User model
        THEN estado has a server_default of 'ACTIVO'."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.user import User

        mapper = sa_inspect(User)
        columns = {c.name: c for c in mapper.columns}
        col = columns["estado"]

        assert col.server_default is not None
        assert col.server_default.arg == "ACTIVO"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_pii_persistence(self, test_session):
        """WHEN a User is created with PII fields
        THEN the record is persisted and PII fields are retrievable."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test PII", slug="test-pii")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id,
            email="pii@test.com",
            email_hash="pii_hash",
            password_hash="$argon2id$hash",
            nombre="PII",
            apellidos="Test",
            dni="encrypted_dni_value",
            cuil="encrypted_cuil_value",
            cbu="encrypted_cbu_value",
            alias_cbu="encrypted_alias",
            banco="Banco Test",
            regional="Zona Norte",
            legajo="LEG-001",
            legajo_profesional="PROF-001",
            facturador=True,
        )
        test_session.add(user)
        await test_session.flush()
        await test_session.refresh(user)

        assert user.dni == "encrypted_dni_value"
        assert user.cuil == "encrypted_cuil_value"
        assert user.cbu == "encrypted_cbu_value"
        assert user.alias_cbu == "encrypted_alias"
        assert user.banco == "Banco Test"
        assert user.regional == "Zona Norte"
        assert user.legajo == "LEG-001"
        assert user.legajo_profesional == "PROF-001"
        assert user.facturador is True
        assert user.estado.value == "ACTIVO"


class TestAsignacionModel:
    """Suite: Asignacion ORM model."""

    def test_asignacion_has_required_fields(self):
        """GIVEN the Asignacion model
        WHEN its columns are inspected
        THEN it has all required fields."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.asignacion import Asignacion

        mapper = sa_inspect(Asignacion)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "usuario_id" in col_names
        assert "rol_id" in col_names
        assert "materia_id" in col_names
        assert "carrera_id" in col_names
        assert "cohorte_id" in col_names
        assert "comisiones" in col_names
        assert "responsable_id" in col_names
        assert "desde" in col_names
        assert "hasta" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    def test_asignacion_nullable_fields(self):
        """GIVEN the Asignacion model
        THEN materia_id, carrera_id, cohorte_id, responsable_id, hasta are nullable."""
        from sqlalchemy import inspect as sa_inspect
        from app.models.asignacion import Asignacion

        mapper = sa_inspect(Asignacion)
        columns = {c.name: c for c in mapper.columns}

        assert columns["materia_id"].nullable is True
        assert columns["carrera_id"].nullable is True
        assert columns["cohorte_id"].nullable is True
        assert columns["responsable_id"].nullable is True
        assert columns["hasta"].nullable is True
        assert columns["desde"].nullable is False
        assert columns["usuario_id"].nullable is False
        assert columns["rol_id"].nullable is False

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_asignacion_creation(self, test_session):
        """WHEN an Asignacion is created with valid FKs
        THEN the record is persisted."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="Test Asig", slug="test-asig")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id, email="asig@test.com",
            email_hash="asig_hash", password_hash="hash",
            nombre="Asig", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        asignacion = Asignacion(
            tenant_id=tenant.id,
            usuario_id=user.id,
            rol_id=rol.id,
            desde=date(2025, 1, 1),
            hasta=date(2025, 12, 31),
            comisiones=["A", "B"],
        )
        test_session.add(asignacion)
        await test_session.flush()
        await test_session.refresh(asignacion)

        assert asignacion.id is not None
        assert asignacion.usuario_id == user.id
        assert asignacion.rol_id == rol.id
        assert asignacion.desde == date(2025, 1, 1)
        assert asignacion.hasta == date(2025, 12, 31)
        assert asignacion.comisiones == ["A", "B"]
        assert asignacion.created_at is not None
        assert asignacion.deleted_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_asignacion_tenant_scope(self, test_session):
        """GIVEN two assignments in different tenants
        WHEN querying by tenant_id
        THEN only the assignments for that tenant are returned."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        t1 = Tenant(name="T1", slug="tenant-1")
        t2 = Tenant(name="T2", slug="tenant-2")
        test_session.add_all([t1, t2])
        await test_session.flush()

        u1 = User(tenant_id=t1.id, email="u1@t.com", email_hash="u1h",
                   password_hash="h", nombre="U1", apellidos="T1")
        u2 = User(tenant_id=t2.id, email="u2@t.com", email_hash="u2h",
                   password_hash="h", nombre="U2", apellidos="T2")
        test_session.add_all([u1, u2])
        await test_session.flush()

        rol = Rol(nombre="TUTOR", descripcion="Tutor")
        test_session.add(rol)
        await test_session.flush()

        a1 = Asignacion(tenant_id=t1.id, usuario_id=u1.id, rol_id=rol.id, desde=date(2025, 1, 1))
        a2 = Asignacion(tenant_id=t2.id, usuario_id=u2.id, rol_id=rol.id, desde=date(2025, 1, 1))
        test_session.add_all([a1, a2])
        await test_session.flush()

        # Query only tenant 1
        from sqlalchemy import select
        result = await test_session.execute(
            select(Asignacion).where(Asignacion.tenant_id == t1.id)
        )
        t1_asigs = list(result.unique().scalars().all())
        assert len(t1_asigs) == 1
        assert t1_asigs[0].usuario_id == u1.id


# ══════════════════════════════════════════════════════════════════════════════
# 8.2 — AsignacionRepository tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAsignacionRepository:
    """Suite: AsignacionRepository DB operations."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_create(self, test_session):
        """GIVEN a valid Asignacion
        WHEN repo.create() is called
        THEN the entity is persisted with an id and correct fields."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="Repo Create", slug="repo-create")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id, email="repo@t.com",
            email_hash="repo_h", password_hash="h",
            nombre="Repo", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        asignacion = Asignacion(
            tenant_id=tenant.id,
            usuario_id=user.id,
            rol_id=rol.id,
            desde=date(2025, 1, 1),
            comisiones=["A"],
        )
        created = await repo.create(asignacion)

        assert created.id is not None
        assert created.usuario_id == user.id
        assert created.rol_id == rol.id
        assert created.desde == date(2025, 1, 1)
        assert created.comisiones == ["A"]
        assert created.created_at is not None
        assert created.deleted_at is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_get_by_usuario(self, test_session):
        """GIVEN 2 users each with an Asignacion
        WHEN get_by_usuario() is called for one user
        THEN only that user's assignments are returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="Repo GetByUser", slug="repo-get-by-user")
        test_session.add(tenant)
        await test_session.flush()

        user_a = User(
            tenant_id=tenant.id, email="a@t.com",
            email_hash="a_h", password_hash="h",
            nombre="UserA", apellidos="T",
        )
        user_b = User(
            tenant_id=tenant.id, email="b@t.com",
            email_hash="b_h", password_hash="h",
            nombre="UserB", apellidos="T",
        )
        test_session.add_all([user_a, user_b])
        await test_session.flush()

        rol = Rol(nombre="TUTOR", descripcion="Tutor")
        test_session.add(rol)
        await test_session.flush()

        asig_a = Asignacion(
            tenant_id=tenant.id, usuario_id=user_a.id, rol_id=rol.id,
            desde=date(2025, 1, 1),
        )
        asig_b = Asignacion(
            tenant_id=tenant.id, usuario_id=user_b.id, rol_id=rol.id,
            desde=date(2025, 1, 1),
        )
        test_session.add_all([asig_a, asig_b])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        results = await repo.get_by_usuario(user_a.id)

        assert len(results) == 1
        assert results[0].usuario_id == user_a.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_active_filter(self, test_session):
        """GIVEN 3 Asignaciones for the same user (vigente, expired, future)
        WHEN get_active_by_usuario() is called
        THEN only the vigente assignment is returned."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="Repo Active", slug="repo-active")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id, email="act@t.com",
            email_hash="act_h", password_hash="h",
            nombre="Active", apellidos="T",
        )
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        # vigente: started in the past, ends in the future
        vigente = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
            desde=date(2000, 1, 1), hasta=date(2050, 12, 31),
        )
        # expired: ended in the past
        expired = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
            desde=date(2000, 1, 1), hasta=date(2020, 12, 31),
        )
        # future: starts in the future
        future = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
            desde=date(2099, 1, 1), hasta=date(2100, 12, 31),
        )
        test_session.add_all([vigente, expired, future])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)
        # Use a reference date to make the test deterministic
        results = await repo.get_active_by_usuario(user.id, reference_date=date(2025, 6, 15))

        assert len(results) == 1
        assert results[0].id == vigente.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_tenant_isolation(self, test_session):
        """GIVEN Asignaciones in 2 different tenants with their own repos
        WHEN each repo queries get_many()
        THEN each returns only its own tenant's assignments."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        t1 = Tenant(name="T1 Isolation", slug="t1-iso")
        t2 = Tenant(name="T2 Isolation", slug="t2-iso")
        test_session.add_all([t1, t2])
        await test_session.flush()

        u1 = User(
            tenant_id=t1.id, email="u1@t.com",
            email_hash="u1h", password_hash="h",
            nombre="U1", apellidos="T",
        )
        u2 = User(
            tenant_id=t2.id, email="u2@t.com",
            email_hash="u2h", password_hash="h",
            nombre="U2", apellidos="T",
        )
        test_session.add_all([u1, u2])
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        a1 = Asignacion(
            tenant_id=t1.id, usuario_id=u1.id, rol_id=rol.id,
            desde=date(2025, 1, 1),
        )
        a2 = Asignacion(
            tenant_id=t2.id, usuario_id=u2.id, rol_id=rol.id,
            desde=date(2025, 1, 1),
        )
        test_session.add_all([a1, a2])
        await test_session.flush()

        repo1 = AsignacionRepository(test_session, tenant_id=t1.id)
        repo2 = AsignacionRepository(test_session, tenant_id=t2.id)

        t1_results = await repo1.get_many()
        t2_results = await repo2.get_many()

        assert len(t1_results) == 1
        assert len(t2_results) == 1
        assert t1_results[0].tenant_id == t1.id
        assert t2_results[0].tenant_id == t2.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_repository_get_many_with_filters(self, test_session):
        """GIVEN Asignaciones with different roles and validity periods
        WHEN get_many_with_filters() is called with different filters
        THEN the correct subset is returned for each filter."""
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="Repo Filters", slug="repo-filters")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id, email="filt@t.com",
            email_hash="filt_h", password_hash="h",
            nombre="Filter", apellidos="T",
        )
        test_session.add(user)
        await test_session.flush()

        rol_a = Rol(nombre="ROL_A", descripcion="Role A")
        rol_b = Rol(nombre="ROL_B", descripcion="Role B")
        test_session.add_all([rol_a, rol_b])
        await test_session.flush()

        # vigente (indefinite)
        v = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol_a.id,
            desde=date(2000, 1, 1), hasta=None,
        )
        # expired
        e = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol_a.id,
            desde=date(2000, 1, 1), hasta=date(2020, 12, 31),
        )
        # future with a different role
        f = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol_b.id,
            desde=date(2099, 1, 1), hasta=date(2100, 12, 31),
        )
        test_session.add_all([v, e, f])
        await test_session.flush()

        repo = AsignacionRepository(test_session, tenant_id=tenant.id)

        # Filter by rol_id = rol_a
        by_rol = await repo.get_many_with_filters(rol_id=rol_a.id)
        assert len(by_rol) == 2
        assert all(a.rol_id == rol_a.id for a in by_rol)

        # Filter vigente=True (using a fixed reference via reference... no, it uses date.today)
        # Use monkeypatch or just ensure the test data is correct for today
        vigentes = await repo.get_many_with_filters(vigente=True)
        assert len(vigentes) == 1
        assert vigentes[0].id == v.id

        # Filter vigente=False
        vencidas = await repo.get_many_with_filters(vigente=False)
        assert len(vencidas) == 1
        assert vencidas[0].id == e.id


# ══════════════════════════════════════════════════════════════════════════════
# 8.3 — Service tests
# ══════════════════════════════════════════════════════════════════════════════


class TestAsignacionCalcularVigencia:
    """Suite: AsignacionService._calcular_vigencia() — helper for validity."""

    def test_vigente_within_range(self):
        """GIVEN desde <= today <= hasta
        WHEN _calcular_vigencia is called
        THEN it returns 'VIGENTE'."""
        from app.services.asignacion_service import AsignacionService

        today = date(2025, 6, 15)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), date(2025, 12, 31), ref=today,
        )
        assert result == "VIGENTE"

    def test_vigente_no_end_date(self):
        """GIVEN desde <= today and hasta is None
        WHEN _calcular_vigencia is called
        THEN it returns 'VIGENTE' (indefinite)."""
        from app.services.asignacion_service import AsignacionService

        today = date(2025, 6, 15)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), None, ref=today,
        )
        assert result == "VIGENTE"

    def test_vencida_past_end_date(self):
        """GIVEN today > hasta
        WHEN _calcular_vigencia is called
        THEN it returns 'VENCIDA'."""
        from app.services.asignacion_service import AsignacionService

        today = date(2026, 6, 15)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), date(2025, 12, 31), ref=today,
        )
        assert result == "VENCIDA"

    def test_vencida_before_start(self):
        """GIVEN today < desde
        WHEN _calcular_vigencia is called
        THEN it returns 'VENCIDA' (not yet started)."""
        from app.services.asignacion_service import AsignacionService

        today = date(2024, 6, 15)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), date(2025, 12, 31), ref=today,
        )
        assert result == "VENCIDA"

    def test_vigente_exact_start(self):
        """GIVEN today == desde
        WHEN _calcular_vigencia is called
        THEN it returns 'VIGENTE'."""
        from app.services.asignacion_service import AsignacionService

        today = date(2025, 1, 1)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), date(2025, 12, 31), ref=today,
        )
        assert result == "VIGENTE"

    def test_vigente_exact_end(self):
        """GIVEN today == hasta
        WHEN _calcular_vigencia is called
        THEN it returns 'VIGENTE'."""
        from app.services.asignacion_service import AsignacionService

        today = date(2025, 12, 31)
        result = AsignacionService._calcular_vigencia(
            date(2025, 1, 1), date(2025, 12, 31), ref=today,
        )
        assert result == "VIGENTE"

    def test_default_ref_is_today(self):
        """GIVEN no reference date
        WHEN _calcular_vigencia is called
        THEN it uses date.today() as reference."""
        from app.services.asignacion_service import AsignacionService

        # Use a range that includes today
        far_past = date(2000, 1, 1)
        result = AsignacionService._calcular_vigencia(far_past, None)
        assert result == "VIGENTE"


class TestUsuarioServiceEncryption:
    """Suite: UsuarioService PII encryption/decryption."""

    def test_encrypt_pii_encrypts_specified_fields(self):
        """GIVEN a User with PII fields set
        WHEN _encrypt_pii is called
        THEN the PII fields are encrypted (not matching input)."""
        from app.services.usuario_service import UsuarioService
        from app.models.user import User

        user = User(
            email="test@test.com", email_hash="hash",
            password_hash="pwd", nombre="Test", apellidos="User",
            tenant_id=uuid.uuid4(),
            dni="12345678",
            cuil="20-12345678-9",
            cbu="0123456789012345678901",
            alias_cbu="mi.alias.cbu",
        )
        UsuarioService._encrypt_pii(user)

        # Fields should be encrypted (not equal to input)
        assert user.dni != "12345678"
        assert user.cuil != "20-12345678-9"
        assert user.cbu != "0123456789012345678901"
        assert user.alias_cbu != "mi.alias.cbu"
        # Should still be strings (Fernet tokens are strings)
        assert isinstance(user.dni, str)
        assert isinstance(user.cuil, str)

    def test_encrypt_decrypt_roundtrip(self):
        """GIVEN a User with encrypted PII
        WHEN _decrypt_pii is called
        THEN the original values are restored."""
        from app.services.usuario_service import UsuarioService
        from app.models.user import User

        user = User(
            email="test@test.com", email_hash="hash",
            password_hash="pwd", nombre="Test", apellidos="User",
            tenant_id=uuid.uuid4(),
            dni="12345678",
            cuil="20-12345678-9",
        )
        # Encrypt
        UsuarioService._encrypt_pii(user)
        encrypted_dni = user.dni
        encrypted_cuil = user.cuil

        # Decrypt
        UsuarioService._decrypt_pii(user)
        assert user.dni == "12345678"
        assert user.cuil == "20-12345678-9"
        # Verify encrypted values were different
        assert encrypted_dni != "12345678"
        assert encrypted_cuil != "20-12345678-9"

    def test_encrypt_none_fields_unchanged(self):
        """GIVEN a User with None PII fields
        WHEN _encrypt_pii is called
        THEN None fields remain None."""
        from app.services.usuario_service import UsuarioService
        from app.models.user import User

        user = User(
            email="test@test.com", email_hash="hash",
            password_hash="pwd", nombre="Test", apellidos="User",
            tenant_id=uuid.uuid4(),
        )
        # All PII fields are None by default
        UsuarioService._encrypt_pii(user)
        assert user.dni is None
        assert user.cuil is None

    def test_decrypt_encrypted_value_success(self):
        """GIVEN an encrypted PII value
        WHEN _decrypt_pii is called
        THEN the original plaintext is restored."""
        from app.services.usuario_service import UsuarioService
        from app.core.security import encrypt_value
        from app.models.user import User

        original = "40567890"
        encrypted = encrypt_value(original)

        user = User(
            email="test@test.com", email_hash="hash",
            password_hash="pwd", nombre="Test", apellidos="User",
            tenant_id=uuid.uuid4(),
            dni=encrypted,
        )
        UsuarioService._decrypt_pii(user)
        assert user.dni == original

    def test_non_pii_fields_untouched(self):
        """GIVEN a User
        WHEN _encrypt_pii is called
        THEN non-PII fields like nombre, apellidos are NOT modified."""
        from app.services.usuario_service import UsuarioService
        from app.models.user import User

        user = User(
            email="test@test.com", email_hash="hash",
            password_hash="pwd", nombre="Juan", apellidos="Pérez",
            tenant_id=uuid.uuid4(),
            dni="12345678",
            legajo="LEG-001",
        )
        UsuarioService._encrypt_pii(user)
        assert user.nombre == "Juan"  # Unchanged
        assert user.apellidos == "Pérez"  # Unchanged
        assert user.legajo == "LEG-001"  # Unchanged (not PII)


# ══════════════════════════════════════════════════════════════════════════════
# 8.4 — GAP-1 tests: resolve_effective_permissions with user_id
# ══════════════════════════════════════════════════════════════════════════════


class TestResolveEffectivePermissionsGAP1:
    """Suite: GAP-1 — resolve_effective_permissions() with user_id."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_id_returns_active_assignments_permissions(self, test_session):
        """GIVEN a user with active assignments
        WHEN resolve_effective_permissions is called with user_id
        THEN permissions from active assignments are returned."""
        from app.services.permiso_service import resolve_effective_permissions
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="GAP1", slug="gap1-test")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="gap1@t.com", email_hash="gap1h",
                     password_hash="h", nombre="GAP1", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        permiso = Permiso(codigo="calificaciones:importar", modulo="calificaciones",
                          accion="importar", descripcion="Importar")
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="global"))
        await test_session.flush()

        # Active assignment (valid today)
        asignacion = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
            desde=date(2000, 1, 1), hasta=None,  # Indefinite
        )
        test_session.add(asignacion)
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(
            test_session, [], request, user_id=user.id,
        )
        assert "calificaciones:importar" in result

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_expired_assignment_does_not_grant(self, test_session):
        """GIVEN a user with an expired assignment
        WHEN resolve_effective_permissions is called with user_id
        THEN permissions from expired assignments are NOT included."""
        from app.services.permiso_service import resolve_effective_permissions
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion

        tenant = Tenant(name="GAP1-EXP", slug="gap1-exp")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="gap1e@t.com", email_hash="gap1eh",
                     password_hash="h", nombre="GAP1E", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        rol = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(rol)
        await test_session.flush()

        permiso = Permiso(codigo="calificaciones:importar", modulo="calificaciones",
                          accion="importar", descripcion="Importar")
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="global"))
        await test_session.flush()

        # Expired assignment (ended last year)
        asignacion = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id, rol_id=rol.id,
            desde=date(2020, 1, 1), hasta=date(2023, 12, 31),
        )
        test_session.add(asignacion)
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(
            test_session, [], request, user_id=user.id,
        )
        assert "calificaciones:importar" not in result

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_legacy_mode_still_works(self, test_session):
        """GIVEN the legacy path with roles list
        WHEN resolve_effective_permissions is called without user_id
        THEN it still resolves from role names (deprecated but functional)."""
        from app.services.permiso_service import resolve_effective_permissions
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        admin = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(admin)
        await test_session.flush()

        p = Permiso(codigo="estado:ver", modulo="estado", accion="ver",
                    descripcion="Ver estado")
        test_session.add(p)
        await test_session.flush()

        test_session.add(RolPermiso(rol_id=admin.id, permiso_id=p.id, alcance="global"))
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        with pytest.warns(DeprecationWarning, match="user_id"):
            result = await resolve_effective_permissions(
                test_session, ["ADMIN"], request,
            )
        assert "estado:ver" in result

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_no_active_assignments_returns_empty(self, test_session):
        """GIVEN a user with no assignments
        WHEN resolve_effective_permissions is called with user_id
        THEN an empty set is returned."""
        from app.services.permiso_service import resolve_effective_permissions
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="GAP1-EMPTY", slug="gap1-empty")
        test_session.add(tenant)
        await test_session.flush()

        user = User(tenant_id=tenant.id, email="gap1mt@t.com", email_hash="gap1mh",
                     password_hash="h", nombre="GAP1M", apellidos="T")
        test_session.add(user)
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(
            test_session, [], request, user_id=user.id,
        )
        assert result == set()


# ══════════════════════════════════════════════════════════════════════════════
# 8.5 — GAP-2 tests: require_permission with alcance='propio'
# ══════════════════════════════════════════════════════════════════════════════


class TestGAP2AlcancePropio:
    """Suite: GAP-2 — require_permission() with alcance='propio'."""

    @pytest.fixture
    def app(self):
        return FastAPI()

    def _make_current_user(self, roles=None):
        from app.schemas.auth import CurrentUser
        return CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=roles or ["PROFESOR"],
            email="prof@test.com",
            nombre="Prof",
            apellidos="Test",
        )

    async def _mock_get_db(self):
        return AsyncMock(spec=object)

    def test_propio_with_ownership_check_allows(self, app):
        """GIVEN require_permission with propio alcance and correct ownership_check
        WHEN the resource belongs to the current user
        THEN 200 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = self._make_current_user()
        resource_owner_id = user.id  # Same as current user

        @app.get("/test-propio/{user_id}")
        async def propio_endpoint(
            _=Depends(require_permission(
                "calificaciones:importar",
                ownership_check=lambda req, uid: str(uid) == str(resource_owner_id),
            )),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = self._mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"calificaciones:importar"}
            mock_alcance.return_value = "propio"

            with TestClient(app) as client:
                response = client.get(f"/test-propio/{user.id}")

        assert response.status_code == 200
        app.dependency_overrides.clear()

    def test_propio_without_ownership_check_returns_403(self, app):
        """GIVEN require_permission with propio alcance and NO ownership_check
        WHEN the endpoint is called
        THEN 403 is returned (fail-closed)."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = self._make_current_user()

        @app.get("/test-propio-no-owner")
        async def propio_endpoint(
            _=Depends(require_permission("calificaciones:importar")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = self._mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"calificaciones:importar"}
            mock_alcance.return_value = "propio"

            with TestClient(app) as client:
                response = client.get("/test-propio-no-owner")

        assert response.status_code == 403
        assert "ownership" in response.json()["detail"].lower()
        app.dependency_overrides.clear()

    def test_general_scope_bypasses_ownership(self, app):
        """GIVEN require_permission with global alcance
        WHEN the endpoint is called
        THEN 200 is returned regardless of ownership."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = self._make_current_user()

        @app.get("/test-global")
        async def global_endpoint(
            _=Depends(require_permission("avisos:confirmar")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = self._mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"avisos:confirmar"}
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-global")

        assert response.status_code == 200
        app.dependency_overrides.clear()

    def test_propio_wrong_owner_returns_403(self, app):
        """GIVEN require_permission with propio alcance and ownership_check
        WHEN the resource does NOT belong to the current user
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = self._make_current_user()
        other_user_id = uuid.uuid4()  # Different user owns the resource

        @app.get("/test-propio-other/{user_id}")
        async def propio_endpoint(
            _=Depends(require_permission(
                "calificaciones:importar",
                ownership_check=lambda req, uid: str(uid) == str(
                    req.path_params.get("user_id", "")
                ),
            )),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = self._mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"calificaciones:importar"}
            mock_alcance.return_value = "propio"

            with TestClient(app) as client:
                response = client.get(f"/test-propio-other/{other_user_id}")

        assert response.status_code == 403
        app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 8.6 — Router integration tests
# ══════════════════════════════════════════════════════════════════════════════


class TestUsuariosRouter:
    """Suite: /admin/usuarios endpoints integration."""

    @pytest.fixture
    def app(self):
        return FastAPI()

    def _make_current_user(self, roles=None):
        from app.schemas.auth import CurrentUser
        return CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=roles or ["ADMIN"],
            email="admin@test.com",
            nombre="Admin",
            apellidos="Test",
            estado="ACTIVO",
        )

    async def _mock_get_db(self):
        return AsyncMock(spec=object)

    async def test_list_usuarios_requires_permission(self, app):
        """GIVEN the usuarios router
        WHEN a user without usuarios:gestionar calls GET /admin/usuarios/
        THEN 403 is returned."""
        from app.api.v1.routers.usuarios import router as usuarios_router
        from app.core.dependencies import get_db

        user = self._make_current_user(roles=["ALUMNO"])
        app.include_router(usuarios_router, prefix="/api/v1")

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_db] = self._mock_get_db

        with patch(
            "app.api.v1.routers.usuarios.get_current_user",
            side_effect=override_get_current_user,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get("/api/v1/admin/usuarios/")

        assert response.status_code in (401, 403)
        app.dependency_overrides.clear()

    async def test_create_usuario_needs_valid_token(self, app):
        """GIVEN the usuarios router
        WHEN no auth token is provided
        THEN 401 is returned."""
        from app.api.v1.routers.usuarios import router as usuarios_router

        app.include_router(usuarios_router, prefix="/api/v1")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/admin/usuarios/",
                json={"email": "test@test.com", "password": "password123",
                      "nombre": "Test", "apellidos": "User"},
            )

        assert response.status_code == 401

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_usuario_by_id_returns_decrypted_pii(self, app, test_session):
        """GIVEN a user with encrypted PII in DB
        WHEN GET /admin/usuarios/{user_id} is called by an admin
        THEN the response includes the decrypted PII fields."""
        from app.api.v1.routers.usuarios import router as usuarios_router
        from app.core.dependencies import get_current_user, get_db
        from app.schemas.auth import CurrentUser
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion
        from app.core.security import encrypt_value, hash_email

        app.include_router(usuarios_router, prefix="/api/v1")

        # ── Setup DB entities ────────────────────────────────────────
        tenant = Tenant(name="Router PII", slug="router-pii")
        test_session.add(tenant)
        await test_session.flush()

        admin_role = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(admin_role)
        await test_session.flush()

        permiso = Permiso(
            codigo="usuarios:gestionar", modulo="usuarios",
            accion="gestionar", descripcion="Gestionar usuarios",
        )
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(
            rol_id=admin_role.id, permiso_id=permiso.id, alcance="global",
        ))
        await test_session.flush()

        # Create user with encrypted PII
        user = User(
            tenant_id=tenant.id,
            email="admin-pii@test.com",
            email_hash=hash_email("admin-pii@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Admin",
            apellidos="PII Test",
            dni=encrypt_value("12345678"),
            cuil=encrypt_value("20-12345678-9"),
            cbu=encrypt_value("0123456789012345678901"),
            alias_cbu=encrypt_value("mi.alias.cbu"),
            banco="Banco Test",
            regional="Zona Norte",
            legajo="LEG-001",
            legajo_profesional="PROF-001",
            facturador=True,
        )
        test_session.add(user)
        await test_session.flush()

        # Active assignment so permission check passes
        asignacion = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id,
            rol_id=admin_role.id,
            desde=date(2000, 1, 1), hasta=None,
        )
        test_session.add(asignacion)
        await test_session.flush()

        # ── Override dependencies ────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return CurrentUser(
                id=user.id,
                tenant_id=tenant.id,
                roles=["ADMIN"],
                email="admin-pii@test.com",
                nombre="Admin",
                apellidos="PII Test",
                estado="ACTIVO",
            )

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/admin/usuarios/{user.id}")

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        # PII fields should be decrypted
        assert data["dni"] == "12345678"
        assert data["cuil"] == "20-12345678-9"
        assert data["cbu"] == "0123456789012345678901"
        assert data["alias_cbu"] == "mi.alias.cbu"
        # Business fields
        assert data["banco"] == "Banco Test"
        assert data["regional"] == "Zona Norte"
        assert data["legajo"] == "LEG-001"
        assert data["legajo_profesional"] == "PROF-001"
        assert data["facturador"] is True
        assert data["estado"] == "ACTIVO"

        app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_update_usuario_updates_fields(self, app, test_session):
        """GIVEN an existing user
        WHEN PATCH /admin/usuarios/{user_id} is called with updated fields
        THEN the response contains the updated values."""
        from app.api.v1.routers.usuarios import router as usuarios_router
        from app.core.dependencies import get_current_user, get_db
        from app.schemas.auth import CurrentUser
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion
        from app.core.security import hash_email

        app.include_router(usuarios_router, prefix="/api/v1")

        # ── Setup DB entities ────────────────────────────────────────
        tenant = Tenant(name="Router Update", slug="router-update")
        test_session.add(tenant)
        await test_session.flush()

        admin_role = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(admin_role)
        await test_session.flush()

        permiso = Permiso(
            codigo="usuarios:gestionar", modulo="usuarios",
            accion="gestionar", descripcion="Gestionar usuarios",
        )
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(
            rol_id=admin_role.id, permiso_id=permiso.id, alcance="global",
        ))
        await test_session.flush()

        user = User(
            tenant_id=tenant.id,
            email="update@test.com",
            email_hash=hash_email("update@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Original",
            apellidos="Name",
        )
        test_session.add(user)
        await test_session.flush()

        # Active assignment for permission check
        asignacion = Asignacion(
            tenant_id=tenant.id, usuario_id=user.id,
            rol_id=admin_role.id,
            desde=date(2000, 1, 1), hasta=None,
        )
        test_session.add(asignacion)
        await test_session.flush()

        # ── Override dependencies ────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return CurrentUser(
                id=user.id,
                tenant_id=tenant.id,
                roles=["ADMIN"],
                email="update@test.com",
                nombre="Original",
                apellidos="Name",
                estado="ACTIVO",
            )

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.patch(
                f"/api/v1/admin/usuarios/{user.id}",
                json={"nombre": "Updated", "apellidos": "User",
                       "regional": "Nueva Regional"},
            )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["nombre"] == "Updated"
        assert data["apellidos"] == "User"
        assert data["regional"] == "Nueva Regional"

        app.dependency_overrides.clear()


class TestAsignacionesRouter:
    """Suite: /admin/usuarios/{id}/asignaciones endpoints integration."""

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

    async def test_list_asignaciones_requires_equipos_asignar(self, app):
        """GIVEN the asignaciones nested router
        WHEN a user without equipos:asignar calls the endpoint
        THEN 403 is returned."""
        from app.api.v1.routers.asignaciones import router as nested_router
        from app.core.dependencies import get_db

        user = self._make_current_user(roles=["ALUMNO"])
        app.include_router(nested_router, prefix="/api/v1")

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_db] = self._mock_get_db

        with patch(
            "app.api.v1.routers.asignaciones.get_current_user",
            side_effect=override_get_current_user,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(
                    f"/api/v1/admin/usuarios/{uuid.uuid4()}/asignaciones",
                )

        assert response.status_code in (401, 403)
        app.dependency_overrides.clear()

    async def test_asignaciones_router_needs_auth(self, app):
        """GIVEN the standalone asignaciones router
        WHEN no auth token is provided
        THEN 401 is returned."""
        from app.api.v1.routers.asignaciones import asignaciones_router

        app.include_router(asignaciones_router, prefix="/api/v1")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/asignaciones/")

        assert response.status_code == 401

    # ── DB-backed integration tests ────────────────────────────────────

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_create_asignacion_endpoint(self, app, test_session):
        """GIVEN a user with equipos:asignar permission
        WHEN POST /admin/usuarios/{id}/asignaciones is called with valid data
        THEN 201 is returned with the created assignment."""
        from app.api.v1.routers.asignaciones import router as nested_router
        from app.core.dependencies import get_current_user, get_db
        from app.schemas.auth import CurrentUser
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion
        from app.models.materia import Materia
        from app.models.carrera import Carrera
        from app.models.cohorte import Cohorte
        from app.models.enums import EstadoEntidad
        from app.core.security import hash_email

        app.include_router(nested_router, prefix="/api/v1")

        # ── Setup DB entities ────────────────────────────────────────
        tenant = Tenant(name="Router Asig", slug="router-asig")
        test_session.add(tenant)
        await test_session.flush()

        coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador")
        test_session.add(coord_role)
        await test_session.flush()

        permiso = Permiso(
            codigo="equipos:asignar", modulo="equipos",
            accion="asignar", descripcion="Asignar equipos",
        )
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(
            rol_id=coord_role.id, permiso_id=permiso.id, alcance="global",
        ))
        await test_session.flush()

        coordinator = User(
            tenant_id=tenant.id,
            email="coord-asig@test.com",
            email_hash=hash_email("coord-asig@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Coord",
            apellidos="Asig Test",
        )
        test_session.add(coordinator)
        await test_session.flush()

        # Active assignment for permission check
        asignacion_perm = Asignacion(
            tenant_id=tenant.id, usuario_id=coordinator.id,
            rol_id=coord_role.id,
            desde=date(2000, 1, 1), hasta=None,
        )
        test_session.add(asignacion_perm)
        await test_session.flush()

        # Create a target user (the one being assigned)
        target_user = User(
            tenant_id=tenant.id,
            email="target@test.com",
            email_hash=hash_email("target@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Target",
            apellidos="User",
        )
        test_session.add(target_user)
        await test_session.flush()

        # Create academic entities for the assignment
        profesor_role = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(profesor_role)
        await test_session.flush()

        materia = Materia(
            tenant_id=tenant.id, codigo="PROG_I",
            nombre="Programación I",
        )
        test_session.add(materia)
        await test_session.flush()

        carrera = Carrera(
            tenant_id=tenant.id, codigo="TUPAD",
            nombre="Tecnicatura Universitaria en Programación",
        )
        test_session.add(carrera)
        await test_session.flush()

        cohorte = Cohorte(
            tenant_id=tenant.id, carrera_id=carrera.id,
            nombre="AGO-2025", anio=2025,
            vig_desde=date(2025, 8, 1),
        )
        test_session.add(cohorte)
        await test_session.flush()

        # ── Override dependencies ────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return CurrentUser(
                id=coordinator.id,
                tenant_id=tenant.id,
                roles=["COORDINADOR"],
                email="coord-asig@test.com",
                nombre="Coord",
                apellidos="Asig Test",
                estado="ACTIVO",
            )

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        payload = {
            "usuario_id": str(target_user.id),
            "rol_id": str(profesor_role.id),
            "materia_id": str(materia.id),
            "carrera_id": str(carrera.id),
            "cohorte_id": str(cohorte.id),
            "comisiones": ["A", "B"],
            "desde": "2025-01-01",
            "hasta": None,
        }

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/admin/usuarios/{target_user.id}/asignaciones",
                json=payload,
            )

        assert response.status_code == 201, \
            f"Expected 201, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["usuario_id"] == str(target_user.id)
        assert data["rol_id"] == str(profesor_role.id)
        assert data["materia_id"] == str(materia.id)
        assert data["comisiones"] == ["A", "B"]
        assert data["desde"] == "2025-01-01"
        assert data["hasta"] is None
        assert data["estado_vigencia"] == "VIGENTE"

        app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_delete_asignacion_soft_delete(self, app, test_session):
        """GIVEN an existing Asignacion
        WHEN DELETE /asignaciones/{asignacion_id} is called
        THEN 204 is returned and the asignacion is soft-deleted."""
        from app.api.v1.routers.asignaciones import asignaciones_router
        from app.core.dependencies import get_current_user, get_db
        from app.schemas.auth import CurrentUser
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso
        from app.models.asignacion import Asignacion
        from app.core.security import hash_email
        from sqlalchemy import select

        app.include_router(asignaciones_router, prefix="/api/v1")

        # ── Setup DB entities ────────────────────────────────────────
        tenant = Tenant(name="Router Del", slug="router-del")
        test_session.add(tenant)
        await test_session.flush()

        coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador")
        test_session.add(coord_role)
        await test_session.flush()

        permiso = Permiso(
            codigo="equipos:asignar", modulo="equipos",
            accion="asignar", descripcion="Asignar equipos",
        )
        test_session.add(permiso)
        await test_session.flush()

        test_session.add(RolPermiso(
            rol_id=coord_role.id, permiso_id=permiso.id, alcance="global",
        ))
        await test_session.flush()

        coordinator = User(
            tenant_id=tenant.id,
            email="coord-del@test.com",
            email_hash=hash_email("coord-del@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Coord",
            apellidos="Del Test",
        )
        test_session.add(coordinator)
        await test_session.flush()

        # Active assignment for permission check
        asignacion_perm = Asignacion(
            tenant_id=tenant.id, usuario_id=coordinator.id,
            rol_id=coord_role.id,
            desde=date(2000, 1, 1), hasta=None,
        )
        test_session.add(asignacion_perm)
        await test_session.flush()

        # The target user for the assignment to delete
        target_user = User(
            tenant_id=tenant.id,
            email="target-del@test.com",
            email_hash=hash_email("target-del@test.com"),
            password_hash="$argon2id$dummy",
            nombre="Target",
            apellidos="Del",
        )
        test_session.add(target_user)
        await test_session.flush()

        profesor_role = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(profesor_role)
        await test_session.flush()

        # The assignment to be deleted
        asignacion_to_delete = Asignacion(
            tenant_id=tenant.id, usuario_id=target_user.id,
            rol_id=profesor_role.id,
            desde=date(2025, 1, 1),
        )
        test_session.add(asignacion_to_delete)
        await test_session.flush()
        await test_session.refresh(asignacion_to_delete)

        asig_id = asignacion_to_delete.id

        # ── Override dependencies ────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return CurrentUser(
                id=coordinator.id,
                tenant_id=tenant.id,
                roles=["COORDINADOR"],
                email="coord-del@test.com",
                nombre="Coord",
                apellidos="Del Test",
                estado="ACTIVO",
            )

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.delete(f"/api/v1/asignaciones/{asig_id}")

        assert response.status_code == 204, \
            f"Expected 204, got {response.status_code}: {response.text}"

        # Verify soft delete in DB
        result = await test_session.execute(
            select(Asignacion).where(Asignacion.id == asig_id)
        )
        deleted_asig = result.unique().scalar_one_or_none()
        assert deleted_asig is not None
        assert deleted_asig.deleted_at is not None

        app.dependency_overrides.clear()
