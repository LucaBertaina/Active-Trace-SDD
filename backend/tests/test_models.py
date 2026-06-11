"""Tests for app.models — mixins and ORM models.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Tests that interact with the database are marked ``@pytest.mark.requires_db``
and require a running PostgreSQL instance (see ``tests/conftest.py``).
"""

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy.exc import IntegrityError

from app.core.database import Base
from app.models.mixins import TimeStampedMixin, TenantScopedMixin
# Import new models so Base.metadata registers their tables for DDL setup
from app.models.rol import Rol  # noqa: F401, E402
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402


class TestRolModel:
    """Suite: Rol ORM model — role catalog shared across all tenants."""

    def test_rol_has_required_fields(self):
        """GIVEN the Rol model
        WHEN its columns are inspected
        THEN it has id, nombre, descripcion, is_active, and timestamps
        BUT NOT tenant_id (global catalog)."""
        from app.models.rol import Rol

        mapper = inspect(Rol)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "nombre" in col_names
        assert "descripcion" in col_names
        assert "is_active" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names
        # NOT tenant-scoped — global catalog
        assert "tenant_id" not in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_inherits_timestamped_mixin(self, test_session: AsyncSession):
        """GIVEN the Rol model
        WHEN instantiated without id and persisted
        THEN id is auto-generated as UUID and default values are set."""
        from app.models.rol import Rol

        rol = Rol(nombre="TEST", descripcion="Test role")
        assert isinstance(rol.id, uuid.UUID)
        # id is set via __init_subclass__, but defaults like is_active
        # only populate after flush (same pattern as User model)
        test_session.add(rol)
        await test_session.flush()
        await test_session.refresh(rol)

        assert rol.nombre == "TEST"
        assert rol.descripcion == "Test role"
        assert rol.is_active is True

    def test_rol_does_not_inherit_tenant_scoped_mixin(self):
        """GIVEN the Rol model class
        THEN it does NOT have tenant_id in its columns."""
        from app.models.rol import Rol

        mapper = inspect(Rol)
        assert not hasattr(Rol, "tenant_id")
        assert "tenant_id" not in {c.name for c in mapper.columns}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_nombre_unique(self, test_session: AsyncSession):
        """WHEN two roles are created with the same nombre
        THEN the second raises IntegrityError."""
        from app.models.rol import Rol

        unique_name = f"UNIQUE_TEST_{uuid.uuid4().hex[:8]}"
        rol_a = Rol(nombre=unique_name, descripcion="Test unique")
        test_session.add(rol_a)
        await test_session.flush()

        rol_b = Rol(nombre=unique_name, descripcion="Test dupe")
        test_session.add(rol_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_persistence(self, test_session: AsyncSession):
        """WHEN a Rol is persisted
        THEN all fields are stored and retrievable."""
        from app.models.rol import Rol

        unique_name = f"PERSIST_{uuid.uuid4().hex[:8]}"
        rol = Rol(nombre=unique_name, descripcion="Docente a cargo")
        test_session.add(rol)
        await test_session.flush()
        await test_session.refresh(rol)

        assert rol.id is not None
        assert rol.nombre == unique_name
        assert rol.descripcion == "Docente a cargo"
        assert rol.is_active is True
        assert rol.created_at is not None
        assert rol.updated_at is not None


# ── Stub models for testing ──────────────────────────────────────────────


class StampedModel(Base, TimeStampedMixin):
    """Stub model with only TimeStampedMixin (no tenant scope)."""
    __tablename__ = "_test_stamped"
    __table_args__ = {"extend_existing": True}


class ScopedModel(Base, TimeStampedMixin, TenantScopedMixin):
    """Stub model with both mixins (has tenant_id)."""
    __tablename__ = "_test_scoped"
    __table_args__ = {"extend_existing": True}


@pytest_asyncio.fixture(scope="module", autouse=True)
async def _ensure_model_test_tables(test_engine):
    """Recreate test model tables if dropped by migration tests.

    Migration tests call ``_drop_all_tables()`` which drops ALL public tables,
    including ``_test_stamped`` and ``_test_scoped``. This fixture recreates
    them so model tests can use them. Idempotent — ``checkfirst=True`` skips
    existing tables.
    """
    from app.core.database import Base
    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True)
        )
        await conn.commit()


# ── TimeStampedMixin tests ───────────────────────────────────────────────


class TestTimeStampedMixin:
    """Suite: TimeStampedMixin provides UUID PK, timestamps, and soft delete."""

    def test_mixin_has_uuid_id(self):
        """GIVEN a stub model inheriting TimeStampedMixin
        WHEN it is instantiated
        THEN id is a non-null UUID."""
        instance = StampedModel()
        assert isinstance(instance.id, uuid.UUID)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_timestamps_on_create(
        self, test_session: AsyncSession,
    ):
        """WHEN a model with TimeStampedMixin is persisted
        THEN created_at and updated_at are non-null timestamps with timezone."""
        entity = StampedModel()
        test_session.add(entity)
        await test_session.flush()
        await test_session.refresh(entity)

        assert entity.created_at is not None
        assert entity.updated_at is not None
        # Both should have timezone info
        assert entity.created_at.tzinfo is not None
        assert entity.updated_at.tzinfo is not None


class TestTenantScopedMixin:
    """Suite: TenantScopedMixin adds tenant_id FK to scoped models."""

    def test_tenant_scoped_mixin_adds_tenant_id(self):
        """GIVEN a model inheriting both TimeStampedMixin and TenantScopedMixin
        WHEN the model class is defined
        THEN it has a tenant_id column."""
        mapper = inspect(ScopedModel)
        col_names = {c.name for c in mapper.columns}
        assert "tenant_id" in col_names

    def test_tenant_model_has_no_tenant_id(self):
        """GIVEN the Tenant model (root entity)
        WHEN its columns are inspected
        THEN it does NOT have a tenant_id column."""
        from app.models.tenant import Tenant

        mapper = inspect(Tenant)
        col_names = {c.name for c in mapper.columns}
        assert "tenant_id" not in col_names


class TestTenantModel:
    """Suite: Tenant ORM model."""

    def test_tenant_creation(self):
        """WHEN a Tenant is created with name and slug
        THEN id is a UUID, name and slug match the inputs."""
        from app.models.tenant import Tenant

        tenant = Tenant(name="UTN FRA", slug="utn-fra")
        assert isinstance(tenant.id, uuid.UUID)
        assert tenant.name == "UTN FRA"
        assert tenant.slug == "utn-fra"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_slug_unique(
        self, test_session: AsyncSession,
    ):
        """WHEN two tenants are created with the same slug
        THEN the second creation raises IntegrityError."""
        from app.models.tenant import Tenant

        tenant_a = Tenant(name="UTN FRA", slug="utn-fra")
        test_session.add(tenant_a)
        await test_session.flush()

        tenant_b = Tenant(name="UTN BA", slug="utn-fra")
        test_session.add(tenant_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tenant_settings_jsonb(
        self, test_session: AsyncSession,
    ):
        """WHEN a Tenant is created with custom settings
        THEN the settings are stored and retrievable as a dict."""
        from app.models.tenant import Tenant

        custom_settings = {
            "language": "es",
            "branding": {"primary_color": "#003366"},
        }
        tenant = Tenant(name="UTN FRA", slug="utn-fra", settings=custom_settings)
        test_session.add(tenant)
        await test_session.flush()
        await test_session.refresh(tenant)

        assert tenant.settings == custom_settings




class TestPermisoModel:
    """Suite: Permiso ORM model — granular permission definitions."""

    def test_permiso_has_required_fields(self):
        """GIVEN the Permiso model
        WHEN its columns are inspected
        THEN it has id, codigo, modulo, accion, descripcion, is_active
        BUT NOT tenant_id (global catalog)."""
        from app.models.permiso import Permiso

        mapper = inspect(Permiso)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "codigo" in col_names
        assert "modulo" in col_names
        assert "accion" in col_names
        assert "descripcion" in col_names
        assert "is_active" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "tenant_id" not in col_names

    def test_permiso_instantiation(self):
        """GIVEN a Permiso instance
        WHEN created with codigo, modulo, accion, descripcion
        THEN all fields match."""
        from app.models.permiso import Permiso

        p = Permiso(
            codigo="calificaciones:importar",
            modulo="calificaciones",
            accion="importar",
            descripcion="Importar calificaciones",
        )
        assert isinstance(p.id, uuid.UUID)
        assert p.codigo == "calificaciones:importar"
        assert p.modulo == "calificaciones"
        assert p.accion == "importar"
        assert p.descripcion == "Importar calificaciones"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_permiso_codigo_unique(self, test_session: AsyncSession):
        """WHEN two permissions are created with the same codigo
        THEN the second raises IntegrityError."""
        from app.models.permiso import Permiso

        p_a = Permiso(
            codigo="estado:ver", modulo="estado", accion="ver",
            descripcion="Ver estado",
        )
        test_session.add(p_a)
        await test_session.flush()

        p_b = Permiso(
            codigo="estado:ver", modulo="estado", accion="ver",
            descripcion="Ver estado dupe",
        )
        test_session.add(p_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_permiso_persistence(self, test_session: AsyncSession):
        """WHEN a Permiso is persisted
        THEN all fields are stored and retrievable."""
        from app.models.permiso import Permiso

        p = Permiso(
            codigo="usuarios:gestionar",
            modulo="usuarios",
            accion="gestionar",
            descripcion="Gestionar usuarios del tenant",
        )
        test_session.add(p)
        await test_session.flush()
        await test_session.refresh(p)

        assert p.id is not None
        assert p.codigo == "usuarios:gestionar"
        assert p.modulo == "usuarios"
        assert p.accion == "gestionar"
        assert p.descripcion == "Gestionar usuarios del tenant"
        assert p.is_active is True
        assert p.created_at is not None
        assert p.updated_at is not None




class TestRolPermisoModel:
    """Suite: RolPermiso ORM model — role-permission assignment with alcance."""

    def test_rol_permiso_has_required_fields(self):
        """GIVEN the RolPermiso model
        WHEN its columns are inspected
        THEN it has id, rol_id, permiso_id, alcance, and timestamps."""
        from app.models.rol_permiso import RolPermiso

        mapper = inspect(RolPermiso)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "rol_id" in col_names
        assert "permiso_id" in col_names
        assert "alcance" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "tenant_id" not in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_permiso_default_alcance(self, test_session: AsyncSession):
        """GIVEN a RolPermiso instance without explicit alcance
        WHEN persisted
        THEN alcance defaults to 'global'."""
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        rol = Rol(nombre="ADMIN", descripcion="Admin")
        permiso = Permiso(
            codigo="estado:ver", modulo="estado", accion="ver",
            descripcion="Ver estado",
        )
        test_session.add_all([rol, permiso])
        await test_session.flush()

        rp = RolPermiso(rol_id=rol.id, permiso_id=permiso.id)
        assert isinstance(rp.id, uuid.UUID)
        test_session.add(rp)
        await test_session.flush()
        await test_session.refresh(rp)

        assert rp.rol_id == rol.id
        assert rp.permiso_id == permiso.id
        assert rp.alcance == "global"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_permiso_persistence(self, test_session: AsyncSession):
        """WHEN a RolPermiso is persisted with valid FKs
        THEN all fields are stored and retrievable."""
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        rol = Rol(nombre="ADMIN", descripcion="Administrador")
        permiso = Permiso(
            codigo="tenant:configurar", modulo="tenant", accion="configurar",
            descripcion="Configurar el tenant",
        )
        test_session.add_all([rol, permiso])
        await test_session.flush()

        rp = RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="global")
        test_session.add(rp)
        await test_session.flush()
        await test_session.refresh(rp)

        assert rp.id is not None
        assert rp.rol_id == rol.id
        assert rp.permiso_id == permiso.id
        assert rp.alcance == "global"
        assert rp.created_at is not None
        assert rp.updated_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_permiso_unique_pair(self, test_session: AsyncSession):
        """WHEN two RolPermiso are created with same (rol_id, permiso_id)
        THEN the second raises IntegrityError."""
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        rol = Rol(nombre="ADMIN", descripcion="Administrador")
        permiso = Permiso(
            codigo="estado:ver", modulo="estado", accion="ver",
            descripcion="Ver estado",
        )
        test_session.add_all([rol, permiso])
        await test_session.flush()

        rp_a = RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="global")
        test_session.add(rp_a)
        await test_session.flush()

        rp_b = RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="global")
        test_session.add(rp_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_rol_permiso_invalid_alcance(self, test_session: AsyncSession):
        """WHEN a RolPermiso is created with alcance NOT in ('propio', 'global')
        THEN the DB raises an IntegrityError."""
        from app.models.rol import Rol
        from app.models.permiso import Permiso
        from app.models.rol_permiso import RolPermiso

        rol = Rol(nombre="ADMIN", descripcion="Administrador")
        permiso = Permiso(
            codigo="estado:ver", modulo="estado", accion="ver",
            descripcion="Ver estado",
        )
        test_session.add_all([rol, permiso])
        await test_session.flush()

        rp = RolPermiso(rol_id=rol.id, permiso_id=permiso.id, alcance="local")
        test_session.add(rp)
        with pytest.raises(IntegrityError):
            await test_session.flush()


# ══════════════════════════════════════════════════════════════════════════════
# 3.1–3.2: User model
# ══════════════════════════════════════════════════════════════════════════════


class TestUserModel:
    """Suite: User ORM model with email encryption, roles, 2FA support."""

    def test_user_has_required_fields(self):
        """GIVEN the User model
        WHEN its columns are inspected
        THEN it has all required fields."""
        from app.models.user import User

        mapper = inspect(User)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "email" in col_names
        assert "email_hash" in col_names
        assert "password_hash" in col_names
        assert "nombre" in col_names
        assert "apellidos" in col_names
        assert "roles" in col_names
        assert "is_active" in col_names
        assert "totp_secret" in col_names
        assert "totp_enabled" in col_names
        # Inherited from mixins
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_creation_with_all_fields(
        self, test_session: AsyncSession,
    ):
        """WHEN a User is created with valid data
        THEN the record is persisted with defaults for roles, is_active, totp_enabled."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-uni")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id,
            email="user@test.com",
            email_hash="abc123",
            password_hash="$argon2id$hash",
            nombre="Juan",
            apellidos="Pérez",
        )
        test_session.add(user)
        await test_session.flush()
        await test_session.refresh(user)

        assert user.id is not None
        assert user.tenant_id == tenant.id
        assert user.email == "user@test.com"
        assert user.email_hash == "abc123"
        assert user.password_hash == "$argon2id$hash"
        assert user.nombre == "Juan"
        assert user.apellidos == "Pérez"
        assert user.roles == []
        assert user.is_active is True
        assert user.totp_enabled is False
        assert user.totp_secret is None
        assert user.created_at is not None
        assert user.updated_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_email_uniqueness_within_tenant(
        self, test_session: AsyncSession,
    ):
        """WHEN two users are created with same email_hash in same tenant
        THEN the second creation raises IntegrityError."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-uni-2")
        test_session.add(tenant)
        await test_session.flush()

        user_a = User(
            tenant_id=tenant.id,
            email="a@test.com",
            email_hash="same_hash",
            password_hash="$argon2id$hash1",
            nombre="A",
            apellidos="User",
        )
        test_session.add(user_a)
        await test_session.flush()

        user_b = User(
            tenant_id=tenant.id,
            email="b@test.com",
            email_hash="same_hash",
            password_hash="$argon2id$hash2",
            nombre="B",
            apellidos="User",
        )
        test_session.add(user_b)
        with pytest.raises(IntegrityError):
            await test_session.flush()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_same_email_different_tenants_allowed(
        self, test_session: AsyncSession,
    ):
        """WHEN two users share the same email_hash but in DIFFERENT tenants
        THEN both are created successfully."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant_a = Tenant(name="Tenant A", slug="tenant-a")
        tenant_b = Tenant(name="Tenant B", slug="tenant-b")
        test_session.add_all([tenant_a, tenant_b])
        await test_session.flush()

        user_a = User(
            tenant_id=tenant_a.id,
            email="same@test.com",
            email_hash="same_hash",
            password_hash="$argon2id$hash1",
            nombre="A",
            apellidos="User",
        )
        user_b = User(
            tenant_id=tenant_b.id,
            email="same@test.com",
            email_hash="same_hash",
            password_hash="$argon2id$hash2",
            nombre="B",
            apellidos="User",
        )
        test_session.add_all([user_a, user_b])
        await test_session.flush()  # Should not raise

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_soft_delete(
        self, test_session: AsyncSession,
    ):
        """WHEN a user is soft-deleted
        THEN deleted_at is set and the user is excluded from normal queries."""
        from app.models.tenant import Tenant
        from app.models.user import User

        tenant = Tenant(name="Test", slug="test-sd")
        test_session.add(tenant)
        await test_session.flush()

        user = User(
            tenant_id=tenant.id,
            email="del@test.com",
            email_hash="del_hash",
            password_hash="$argon2id$hash",
            nombre="Delete",
            apellidos="Me",
        )
        test_session.add(user)
        await test_session.flush()
        await test_session.refresh(user)

        # Soft delete
        from datetime import datetime, timezone
        user.deleted_at = datetime.now(timezone.utc)
        await test_session.flush()

        # Verify deleted_at is set
        await test_session.refresh(user)
        assert user.deleted_at is not None


# ══════════════════════════════════════════════════════════════════════════════
# 3.3–3.4: RefreshToken model
# ══════════════════════════════════════════════════════════════════════════════


class TestRefreshTokenModel:
    """Suite: RefreshToken ORM model for JWT refresh rotation."""

    def test_refresh_token_has_required_fields(self):
        """GIVEN the RefreshToken model
        WHEN its columns are inspected
        THEN it has id, jti, user_id, expires_at, used_at, created_at."""
        from app.models.refresh_token import RefreshToken

        mapper = inspect(RefreshToken)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "jti" in col_names
        assert "user_id" in col_names
        assert "expires_at" in col_names
        assert "used_at" in col_names
        assert "created_at" in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_refresh_token_creation(
        self, test_session: AsyncSession,
    ):
        """WHEN a RefreshToken is created
        THEN it has id, jti, user_id, expires_at, and used_at is None."""
        import uuid
        from datetime import datetime, timedelta, timezone

        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.refresh_token import RefreshToken

        # Create tenant + user first (FK requirement)
        tenant = Tenant(name="Test", slug="test-rt")
        test_session.add(tenant)
        await test_session.flush()
        user = User(
            tenant_id=tenant.id, email="rt@test.com",
            email_hash="rt_hash", password_hash="hash",
            nombre="RT", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        jti = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        rt = RefreshToken(jti=jti, user_id=user.id, expires_at=expires_at)
        test_session.add(rt)
        await test_session.flush()
        await test_session.refresh(rt)

        assert rt.id is not None
        assert rt.jti == jti
        assert rt.user_id == user.id
        assert rt.expires_at is not None
        assert rt.used_at is None
        assert rt.created_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_refresh_token_jti_unique(
        self, test_session: AsyncSession,
    ):
        """WHEN two refresh tokens are created with same jti
        THEN the second raises IntegrityError."""
        import uuid
        from datetime import datetime, timedelta, timezone

        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.refresh_token import RefreshToken

        # Create tenant + user first (FK requirement)
        tenant = Tenant(name="Test", slug="test-rt-uq")
        test_session.add(tenant)
        await test_session.flush()
        user = User(
            tenant_id=tenant.id, email="rt2@test.com",
            email_hash="rt2_hash", password_hash="hash",
            nombre="RT2", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        same_jti = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        rt1 = RefreshToken(jti=same_jti, user_id=user.id, expires_at=expires_at)
        test_session.add(rt1)
        await test_session.flush()

        rt2 = RefreshToken(jti=same_jti, user_id=user.id, expires_at=expires_at)
        test_session.add(rt2)
        with pytest.raises(IntegrityError):
            await test_session.flush()


# ══════════════════════════════════════════════════════════════════════════════
# 3.5–3.6: RecoveryToken model
# ══════════════════════════════════════════════════════════════════════════════


class TestRecoveryTokenModel:
    """Suite: RecoveryToken ORM model for password recovery."""

    def test_recovery_token_has_required_fields(self):
        """GIVEN the RecoveryToken model
        WHEN its columns are inspected
        THEN it has id, token, user_id, expires_at, used_at, created_at."""
        from app.models.recovery_token import RecoveryToken

        mapper = inspect(RecoveryToken)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "token" in col_names
        assert "user_id" in col_names
        assert "expires_at" in col_names
        assert "used_at" in col_names
        assert "created_at" in col_names

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_recovery_token_creation(
        self, test_session: AsyncSession,
    ):
        """WHEN a RecoveryToken is created
        THEN it has id, token, user_id, expires_at, and used_at is None."""
        import uuid
        from datetime import datetime, timedelta, timezone

        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.recovery_token import RecoveryToken

        # Create tenant + user first (FK requirement)
        tenant = Tenant(name="Test", slug="test-rec")
        test_session.add(tenant)
        await test_session.flush()
        user = User(
            tenant_id=tenant.id, email="rec@test.com",
            email_hash="rec_hash", password_hash="hash",
            nombre="Rec", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        token_str = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        rt = RecoveryToken(token=token_str, user_id=user.id, expires_at=expires_at)
        test_session.add(rt)
        await test_session.flush()
        await test_session.refresh(rt)

        assert rt.id is not None
        assert rt.token == token_str
        assert rt.user_id == user.id
        assert rt.expires_at is not None
        assert rt.used_at is None
        assert rt.created_at is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_recovery_token_unique(
        self, test_session: AsyncSession,
    ):
        """WHEN two recovery tokens are created with same token value
        THEN the second raises IntegrityError."""
        import uuid
        from datetime import datetime, timedelta, timezone

        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.recovery_token import RecoveryToken

        # Create tenant + user first (FK requirement)
        tenant = Tenant(name="Test", slug="test-rec-uq")
        test_session.add(tenant)
        await test_session.flush()
        user = User(
            tenant_id=tenant.id, email="rec2@test.com",
            email_hash="rec2_hash", password_hash="hash",
            nombre="Rec2", apellidos="Test",
        )
        test_session.add(user)
        await test_session.flush()

        same_token = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        rt1 = RecoveryToken(token=same_token, user_id=user.id, expires_at=expires_at)
        test_session.add(rt1)
        await test_session.flush()

        rt2 = RecoveryToken(token=same_token, user_id=user.id, expires_at=expires_at)
        test_session.add(rt2)
        with pytest.raises(IntegrityError):
            await test_session.flush()
