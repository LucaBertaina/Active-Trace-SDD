"""Tests for AuditLog model, repository, and service — Strict TDD.

Grupo 1: Modelo AuditLog + Repositorio
Grupo 3: Audit Service
Grupo 4: CurrentUser + Impersonación Context
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession

# Import models at module level to register with Base.metadata for DDL
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.materia import Materia  # noqa: F401


# ══════════════════════════════════════════════════════════════════════════════
# Grupo 1 — Modelo AuditLog
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditLogModel:
    """Suite: AuditLog ORM model — append-only audit trail."""

    def test_audit_log_model_fields(self):
        """GIVEN the AuditLog model
        WHEN its columns are inspected
        THEN it has id, tenant_id, fecha_hora, actor_id, impersonado_id,
        materia_id, accion, detalle, filas_afectadas, ip, user_agent
        AND it does NOT have created_at, updated_at, deleted_at
        AND it does NOT inherit TimeStampedMixin or TenantScopedMixin."""
        from app.models.audit_log import AuditLog

        mapper = inspect(AuditLog)
        col_names = {c.name for c in mapper.columns}

        # Required fields
        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "fecha_hora" in col_names
        assert "actor_id" in col_names
        assert "accion" in col_names
        assert "filas_afectadas" in col_names
        assert "ip" in col_names

        # Optional fields
        assert "impersonado_id" in col_names
        assert "materia_id" in col_names
        assert "detalle" in col_names
        assert "user_agent" in col_names

        # MUST NOT have TimeStampedMixin fields
        assert "created_at" not in col_names
        assert "updated_at" not in col_names
        assert "deleted_at" not in col_names

        # Verify no inheritance from mixins — AuditLog should NOT have
        # the `created_at` attribute that TimeStampedMixin provides
        assert not hasattr(AuditLog, "created_at")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_persists_all_fields(self, test_session: AsyncSession):
        """WHEN an AuditLog is created with all fields
        THEN all fields are persisted correctly."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog

        tenant = Tenant(name="Test Audit", slug="test-audit")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="actor@test.com",
            email_hash="actor_hash",
            password_hash="hash",
            nombre="Actor",
            apellidos="Test",
        )
        test_session.add(actor)
        await test_session.flush()

        target = User(
            tenant_id=tenant.id,
            email="target@test.com",
            email_hash="target_hash",
            password_hash="hash",
            nombre="Target",
            apellidos="Test",
        )
        test_session.add(target)
        await test_session.flush()

        entry = AuditLog(
            tenant_id=tenant.id,
            actor_id=actor.id,
            impersonado_id=target.id,
            accion="CALIFICACIONES_IMPORTAR",
            detalle={"archivo": "notas.xlsx", "curso": "matematicas"},
            filas_afectadas=42,
            ip="192.168.1.1",
            user_agent="pytest/1.0",
        )
        test_session.add(entry)
        await test_session.flush()
        await test_session.refresh(entry)

        assert entry.id is not None
        assert isinstance(entry.id, uuid.UUID)
        assert entry.tenant_id == tenant.id
        assert entry.actor_id == actor.id
        assert entry.impersonado_id == target.id
        assert entry.accion == "CALIFICACIONES_IMPORTAR"
        assert entry.detalle == {"archivo": "notas.xlsx", "curso": "matematicas"}
        assert entry.filas_afectadas == 42
        assert entry.ip == "192.168.1.1"
        assert entry.user_agent == "pytest/1.0"
        assert entry.fecha_hora is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_default_filas_afectadas(self, test_session: AsyncSession):
        """WHEN an AuditLog is created without filas_afectadas
        THEN it defaults to 0."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog

        tenant = Tenant(name="Test Audit2", slug="test-audit2")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="actor2@test.com",
            email_hash="actor2_hash",
            password_hash="hash",
            nombre="Actor2",
            apellidos="Test",
        )
        test_session.add(actor)
        await test_session.flush()

        entry = AuditLog(
            tenant_id=tenant.id,
            actor_id=actor.id,
            accion="PADRON_CARGAR",
            ip="10.0.0.1",
        )
        test_session.add(entry)
        await test_session.flush()
        await test_session.refresh(entry)

        assert entry.filas_afectadas == 0
        assert entry.detalle is None
        assert entry.impersonado_id is None
        assert entry.materia_id is None
        assert entry.user_agent is None


# ══════════════════════════════════════════════════════════════════════════════
# Grupo 1 — AuditLog Repository
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditLogRepository:
    """Suite: AuditLogRepository — solo create + get + get_many."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_create(self, test_session: AsyncSession):
        """WHEN creating an AuditLog via repository
        THEN the record is persisted and returned with generated fields."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant = Tenant(name="Repo Test", slug="repo-test")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="repo_actor@test.com",
            email_hash="repo_actor_hash",
            password_hash="hash",
            nombre="Repo",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        repo = AuditLogRepository(test_session)
        entry = AuditLog(
            tenant_id=tenant.id,
            actor_id=actor.id,
            accion="COMUNICACION_ENVIAR",
            filas_afectadas=10,
            ip="SYSTEM",
        )
        created = await repo.create(entry)

        assert created.id is not None
        assert created.tenant_id == tenant.id
        assert created.actor_id == actor.id
        assert created.accion == "COMUNICACION_ENVIAR"
        assert created.filas_afectadas == 10
        assert created.ip == "SYSTEM"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_get(self, test_session: AsyncSession):
        """WHEN getting an AuditLog by id via repository
        THEN the correct record is returned."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant = Tenant(name="Repo Get", slug="repo-get")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="repo_get@test.com",
            email_hash="repo_get_hash",
            password_hash="hash",
            nombre="RepoGet",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        repo = AuditLogRepository(test_session)
        entry = AuditLog(
            tenant_id=tenant.id,
            actor_id=actor.id,
            accion="ASIGNACION_MODIFICAR",
            ip="SYSTEM",
        )
        created = await repo.create(entry)

        fetched = await repo.get(created.id)
        assert fetched is not None
        assert fetched.id == created.id
        assert fetched.accion == "ASIGNACION_MODIFICAR"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_get_nonexistent(self, test_session: AsyncSession):
        """WHEN getting a non-existent id
        THEN None is returned."""
        from app.repositories.audit_log_repository import AuditLogRepository

        repo = AuditLogRepository(test_session)
        result = await repo.get(uuid.uuid4())
        assert result is None

    def test_audit_log_repository_no_update(self):
        """WHEN inspecting AuditLogRepository
        THEN it does NOT have an update() method."""
        from app.repositories.audit_log_repository import AuditLogRepository

        assert not hasattr(AuditLogRepository, "update")
        assert "update" not in dir(AuditLogRepository)

    def test_audit_log_repository_no_soft_delete(self):
        """WHEN inspecting AuditLogRepository
        THEN it does NOT have soft_delete() method."""
        from app.repositories.audit_log_repository import AuditLogRepository

        assert not hasattr(AuditLogRepository, "soft_delete")
        assert "soft_delete" not in dir(AuditLogRepository)

    def test_audit_log_repository_not_inherits_base(self):
        """WHEN inspecting AuditLogRepository
        THEN it does NOT inherit from BaseRepository."""
        from app.repositories.audit_log_repository import AuditLogRepository
        from app.repositories.base import BaseRepository

        assert not issubclass(AuditLogRepository, BaseRepository)

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_get_many(
        self, test_session: AsyncSession,
    ):
        """WHEN calling get_many with filters and pagination
        THEN entries are returned ordered by (tenant_id, fecha_hora DESC)."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository
        from datetime import datetime, timedelta, timezone

        tenant = Tenant(name="Repo Many", slug="repo-many")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="repo_many@test.com",
            email_hash="repo_many_hash",
            password_hash="hash",
            nombre="RepoMany",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        repo = AuditLogRepository(test_session)
        now = datetime.now(timezone.utc)

        # Create entries with explicit timestamps for ordering
        entries = []
        for i in range(3):
            e = AuditLog(
                tenant_id=tenant.id,
                actor_id=actor.id,
                accion="TEST_ACCION",
                filas_afectadas=i,
                ip="SYSTEM",
                fecha_hora=now - timedelta(hours=i),
            )
            created = await repo.create(e)
            entries.append(created)

        # get_many without filters returns all 3 ordered by fecha_hora DESC
        results = await repo.get_many(tenant_id=tenant.id, limit=10, offset=0)
        assert len(results) == 3
        # Most recent first (index 0 created at now) then older
        assert results[0].id == entries[0].id  # most recent first
        assert results[1].id == entries[1].id
        assert results[2].id == entries[2].id  # oldest last

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_get_many_with_filters(
        self, test_session: AsyncSession,
    ):
        """WHEN calling get_many with accion filter
        THEN only matching entries are returned."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant = Tenant(name="Repo Filter", slug="repo-filter")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="repo_filter@test.com",
            email_hash="repo_filter_hash",
            password_hash="hash",
            nombre="RepoFilter",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        repo = AuditLogRepository(test_session)

        await repo.create(AuditLog(
            tenant_id=tenant.id, actor_id=actor.id,
            accion="ACCION_A", ip="SYSTEM",
        ))
        await repo.create(AuditLog(
            tenant_id=tenant.id, actor_id=actor.id,
            accion="ACCION_B", ip="SYSTEM",
        ))
        await repo.create(AuditLog(
            tenant_id=tenant.id, actor_id=actor.id,
            accion="ACCION_A", ip="SYSTEM",
        ))

        results = await repo.get_many(
            tenant_id=tenant.id, accion="ACCION_A", limit=10, offset=0,
        )
        assert len(results) == 2
        for r in results:
            assert r.accion == "ACCION_A"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_get_many_pagination(
        self, test_session: AsyncSession,
    ):
        """WHEN calling get_many with limit and offset
        THEN pagination is applied correctly."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant = Tenant(name="Repo Page", slug="repo-page")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="repo_page@test.com",
            email_hash="repo_page_hash",
            password_hash="hash",
            nombre="RepoPage",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        repo = AuditLogRepository(test_session)
        for i in range(5):
            await repo.create(AuditLog(
                tenant_id=tenant.id, actor_id=actor.id,
                accion="PAGINACION", filas_afectadas=i, ip="SYSTEM",
            ))

        # limit=2, offset=1 → 1 entry (index 1..2 of 0..4 DESC)
        results = await repo.get_many(
            tenant_id=tenant.id, limit=2, offset=1,
        )
        assert len(results) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_log_repository_multi_tenant_isolation(
        self, test_session: AsyncSession,
    ):
        """WHEN tenants A and B have audit entries
        THEN get_many for tenant A only returns A's entries."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.audit_log import AuditLog
        from app.repositories.audit_log_repository import AuditLogRepository

        tenant_a = Tenant(name="Isolation A", slug="iso-a")
        tenant_b = Tenant(name="Isolation B", slug="iso-b")
        test_session.add_all([tenant_a, tenant_b])
        await test_session.flush()

        actor_a = User(
            tenant_id=tenant_a.id, email="iso_a@test.com",
            email_hash="iso_a_hash", password_hash="hash",
            nombre="IsoA", apellidos="Test",
        )
        actor_b = User(
            tenant_id=tenant_b.id, email="iso_b@test.com",
            email_hash="iso_b_hash", password_hash="hash",
            nombre="IsoB", apellidos="Test",
        )
        test_session.add_all([actor_a, actor_b])
        await test_session.flush()

        repo = AuditLogRepository(test_session)
        await repo.create(AuditLog(
            tenant_id=tenant_a.id, actor_id=actor_a.id,
            accion="TENANT_A", ip="SYSTEM",
        ))
        await repo.create(AuditLog(
            tenant_id=tenant_b.id, actor_id=actor_b.id,
            accion="TENANT_B", ip="SYSTEM",
        ))

        results_a = await repo.get_many(tenant_id=tenant_a.id, limit=10, offset=0)
        assert len(results_a) == 1
        assert results_a[0].accion == "TENANT_A"

        results_b = await repo.get_many(tenant_id=tenant_b.id, limit=10, offset=0)
        assert len(results_b) == 1
        assert results_b[0].accion == "TENANT_B"


# ══════════════════════════════════════════════════════════════════════════════
# Grupo 3 — Audit Service
# ══════════════════════════════════════════════════════════════════════════════


class TestAuditConstants:
    """Suite: Action code constants in audit_service."""

    def test_audit_constants_have_correct_values(self):
        """WHEN inspecting audit action constants
        THEN each has the expected string value."""
        from app.services.audit_service import (
            AUDIT_CALIFICACIONES_IMPORTAR,
            AUDIT_PADRON_CARGAR,
            AUDIT_COMUNICACION_ENVIAR,
            AUDIT_ASIGNACION_MODIFICAR,
            AUDIT_LIQUIDACION_CERRAR,
            AUDIT_IMPERSONACION_INICIAR,
            AUDIT_IMPERSONACION_FINALIZAR,
        )

        assert AUDIT_CALIFICACIONES_IMPORTAR == "CALIFICACIONES_IMPORTAR"
        assert AUDIT_PADRON_CARGAR == "PADRON_CARGAR"
        assert AUDIT_COMUNICACION_ENVIAR == "COMUNICACION_ENVIAR"
        assert AUDIT_ASIGNACION_MODIFICAR == "ASIGNACION_MODIFICAR"
        assert AUDIT_LIQUIDACION_CERRAR == "LIQUIDACION_CERRAR"
        assert AUDIT_IMPERSONACION_INICIAR == "IMPERSONACION_INICIAR"
        assert AUDIT_IMPERSONACION_FINALIZAR == "IMPERSONACION_FINALIZAR"


class TestAuditService:
    """Suite: audit() function."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_creates_entry(self, test_session: AsyncSession):
        """WHEN calling audit() with minimum parameters
        THEN a new AuditLog record is created in DB."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc Test", slug="svc-test")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_actor@test.com",
            email_hash="svc_actor_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="Actor",
        )
        test_session.add(actor)
        await test_session.flush()

        entry = await audit(
            db=test_session,
            accion="CALIFICACIONES_IMPORTAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
            filas_afectadas=42,
        )

        assert entry is not None
        assert entry.id is not None
        assert entry.accion == "CALIFICACIONES_IMPORTAR"
        assert entry.actor_id == actor.id
        assert entry.tenant_id == tenant.id
        assert entry.filas_afectadas == 42
        assert entry.ip == "SYSTEM"
        assert entry.detalle is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_with_detalle(self, test_session: AsyncSession):
        """WHEN calling audit() with detalle JSON
        THEN the detalle is persisted correctly."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc Detalle", slug="svc-detalle")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_detalle@test.com",
            email_hash="svc_detalle_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="Detalle",
        )
        test_session.add(actor)
        await test_session.flush()

        detalle = {"curso": "matematicas", "archivo": "notas.xlsx"}
        entry = await audit(
            db=test_session,
            accion="CALIFICACIONES_IMPORTAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
            detalle=detalle,
        )

        assert entry.detalle == detalle

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_with_impersonacion(self, test_session: AsyncSession):
        """WHEN calling audit() with impersonado_id
        THEN both actor_id and impersonado_id are persisted."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc Impr", slug="svc-impr")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_impr_actor@test.com",
            email_hash="svc_impr_actor_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="ImprActor",
        )
        impersonado = User(
            tenant_id=tenant.id,
            email="svc_impr_target@test.com",
            email_hash="svc_impr_target_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="ImprTarget",
        )
        test_session.add_all([actor, impersonado])
        await test_session.flush()

        entry = await audit(
            db=test_session,
            accion="IMPERSONACION_INICIAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
            impersonado_id=impersonado.id,
        )

        assert entry.actor_id == actor.id
        assert entry.impersonado_id == impersonado.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_with_materia(self, test_session: AsyncSession):
        """WHEN calling audit() with materia_id
        THEN the materia_id is persisted."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.models.materia import Materia
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc Mat", slug="svc-mat")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_mat_actor@test.com",
            email_hash="svc_mat_actor_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="Mat",
        )
        materia = Materia(
            tenant_id=tenant.id,
            codigo="MATE101",
            nombre="Matemáticas",
        )
        test_session.add_all([actor, materia])
        await test_session.flush()

        entry = await audit(
            db=test_session,
            accion="CALIFICACIONES_IMPORTAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
            materia_id=materia.id,
        )

        assert entry.materia_id == materia.id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_default_ip(self, test_session: AsyncSession):
        """WHEN calling audit() without explicit ip
        THEN ip defaults to 'SYSTEM'."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc IP", slug="svc-ip")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_ip@test.com",
            email_hash="svc_ip_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="IP",
        )
        test_session.add(actor)
        await test_session.flush()

        entry = await audit(
            db=test_session,
            accion="PADRON_CARGAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
        )
        assert entry.ip == "SYSTEM"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_audit_service_with_user_agent(self, test_session: AsyncSession):
        """WHEN calling audit() with user_agent
        THEN it is persisted."""
        from app.models.tenant import Tenant
        from app.models.user import User
        from app.services.audit_service import audit

        tenant = Tenant(name="Svc UA", slug="svc-ua")
        test_session.add(tenant)
        await test_session.flush()

        actor = User(
            tenant_id=tenant.id,
            email="svc_ua@test.com",
            email_hash="svc_ua_hash",
            password_hash="hash",
            nombre="Svc",
            apellidos="UA",
        )
        test_session.add(actor)
        await test_session.flush()

        entry = await audit(
            db=test_session,
            accion="LIQUIDACION_CERRAR",
            actor_id=actor.id,
            tenant_id=tenant.id,
            user_agent="Mozilla/5.0",
        )
        assert entry.user_agent == "Mozilla/5.0"


# ══════════════════════════════════════════════════════════════════════════════
# Grupo 4 — CurrentUser + Impersonación Context
# ══════════════════════════════════════════════════════════════════════════════


class TestCurrentUserImpersonacion:
    """Suite: CurrentUser schema with impersonado_id field."""

    def test_current_user_impersonado_id_field(self):
        """GIVEN the CurrentUser schema
        WHEN instantiated without impersonado_id
        THEN it defaults to None.
        WHEN instantiated with impersonado_id
        THEN it is set correctly."""
        from app.schemas.auth import CurrentUser

        user = CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=["ADMIN"],
            email="admin@test.com",
            nombre="Admin",
            apellidos="Test",
        )
        assert user.impersonado_id is None

        imp_id = uuid.uuid4()
        user2 = CurrentUser(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            roles=["ADMIN"],
            email="admin@test.com",
            nombre="Admin",
            apellidos="Test",
            impersonado_id=imp_id,
        )
        assert user2.impersonado_id == imp_id


class TestImpersonationContext:
    """Suite: contextvars for impersonation."""

    def test_impersonation_context_var(self):
        """WHEN set_impersonated_user() is called
        THEN get_impersonated_user() returns the value.
        WHEN clear_impersonation() is called
        THEN get_impersonated_user() returns None."""
        from app.core.impersonacion import (
            set_impersonated_user,
            get_impersonated_user,
            clear_impersonation,
        )

        assert get_impersonated_user() is None

        uid = uuid.uuid4()
        set_impersonated_user(uid)
        assert get_impersonated_user() == uid

        clear_impersonation()
        assert get_impersonated_user() is None

    def test_impersonation_cleared_between_contexts(self):
        """WHEN impersonation is set in one context
        THEN it does NOT leak to another context (simulated via clear)."""
        from app.core.impersonacion import (
            set_impersonated_user,
            get_impersonated_user,
            clear_impersonation,
        )

        # Set in "first request"
        uid = uuid.uuid4()
        set_impersonated_user(uid)
        assert get_impersonated_user() == uid

        # "Second request" — should start clean
        clear_impersonation()
        assert get_impersonated_user() is None
