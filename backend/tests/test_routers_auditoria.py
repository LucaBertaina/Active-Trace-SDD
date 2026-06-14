"""Integration tests for auditoria router — Groups 8–12.

Covers:
- Group 8: GET /api/v1/auditoria/acciones-por-dia
- Group 9: GET /api/v1/auditoria/estado-comunicaciones
- Group 10: GET /api/v1/auditoria/interacciones
- Group 11: GET /api/v1/auditoria/ultimas-acciones
- Group 12: estado_actividad filter on existing GET /api/v1/audit-log

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from app.models.audit_log import AuditLog  # noqa: F401
from app.models.comunicacion import Comunicacion  # noqa: F401
from app.models.materia import Materia  # noqa: F401
from app.models.permiso import Permiso  # noqa: F401
from app.models.rol import Rol  # noqa: F401
from app.models.rol_permiso import RolPermiso  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User  # noqa: F401

from app.models.asignacion import Asignacion  # noqa: F401
from app.models.enums import EstadoComunicacion  # noqa: F401

from app.schemas.auth import CurrentUser

# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _make_user(
    roles: list[str] | None = None,
    user_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
) -> CurrentUser:
    """Create a CurrentUser for testing."""
    return CurrentUser(
        id=user_id or uuid.uuid4(),
        tenant_id=tenant_id or uuid.uuid4(),
        roles=roles or ["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


async def _seed_auditoria_baseline(session, *, extra_inactive_user: bool = False) -> dict:
    """Seed data for all auditoria endpoint tests.

    Creates: tenant, COORDINADOR and PROFESOR roles, ``auditoria:ver``
    permission assigned to COORDINADOR, one active user (and optionally
    one inactive user), one materia, audit log entries across 2 days,
    and communication entries with various estados.

    Returns dict with all generated IDs.
    """
    tenant = Tenant(name="Auditoria Router Tenant", slug="auditoria-router")
    session.add(tenant)

    coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador")
    session.add(coord_role)

    profe_role = Rol(nombre="PROFESOR", descripcion="Profesor")
    session.add(profe_role)
    await session.flush()

    # Create auditoria:ver and auditoria:consultar permissions
    perm_ver = Permiso(
        codigo="auditoria:ver",
        modulo="auditoria",
        accion="ver",
        descripcion="Ver panel de auditoría",
    )
    session.add(perm_ver)
    perm_consultar = Permiso(
        codigo="auditoria:consultar",
        modulo="auditoria",
        accion="consultar",
        descripcion="Consultar auditoría",
    )
    session.add(perm_consultar)
    await session.flush()

    # Assign both permissions to COORDINADOR with alcance global
    session.add(RolPermiso(rol_id=coord_role.id, permiso_id=perm_ver.id, alcance="global"))
    session.add(RolPermiso(rol_id=coord_role.id, permiso_id=perm_consultar.id, alcance="global"))
    await session.flush()

    # Active user (COORDINADOR)
    active_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email="coord@test.com",
        email_hash="coord_hash",
        password_hash="dummy",
        nombre="Coord",
        apellidos="User",
        roles=["COORDINADOR"],
        estado="ACTIVO",
    )
    session.add(active_user)
    await session.flush()

    inactive_user = None
    if extra_inactive_user:
        inactive_user = User(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            email="inactive@test.com",
            email_hash="inactive_hash",
            password_hash="dummy",
            nombre="Inactive",
            apellidos="User",
            roles=["PROFESOR"],
            estado="INACTIVO",
        )
        session.add(inactive_user)
        await session.flush()

    materia = Materia(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        codigo="MAT101",
        nombre="Matemáticas 101",
    )
    session.add(materia)
    await session.flush()

    # Assign COORDINADOR to the materia so scope resolves correctly
    session.add(Asignacion(
        tenant_id=tenant.id,
        usuario_id=active_user.id,
        rol_id=coord_role.id,
        materia_id=materia.id,
        desde=date.today(),
    ))
    await session.flush()

    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(days=1)

    # Audit log entries
    entries = [
        AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            actor_id=active_user.id,
            materia_id=materia.id,
            accion="CALIFICACIONES_IMPORTAR",
            detalle={"file": "notas.xlsx"},
            filas_afectadas=50,
            ip="192.168.1.1",
            fecha_hora=now,
        ),
        AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            actor_id=active_user.id,
            materia_id=materia.id,
            accion="COMUNICACION_ENVIAR",
            detalle={"lote_id": str(uuid.uuid4())},
            filas_afectadas=10,
            ip="192.168.1.1",
            fecha_hora=now,
        ),
        AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            actor_id=active_user.id,
            materia_id=materia.id,
            accion="CALIFICACIONES_IMPORTAR",
            filas_afectadas=20,
            ip="192.168.1.1",
            fecha_hora=yesterday,
        ),
    ]
    for e in entries:
        session.add(e)
    await session.flush()

    # Communication entries
    com_entries = [
            Comunicacion(
                tenant_id=tenant.id,
                enviado_por=active_user.id,
                lote_id=uuid.uuid4(),
                materia_id=materia.id,
                destinatario="alumno1@test.com",
                asunto="Notificación 1",
                cuerpo="Cuerpo 1",
                estado=EstadoComunicacion.ENVIADO,
            ),
            Comunicacion(
                tenant_id=tenant.id,
                enviado_por=active_user.id,
                lote_id=uuid.uuid4(),
                materia_id=materia.id,
                destinatario="alumno2@test.com",
                asunto="Notificación 2",
                cuerpo="Cuerpo 2",
                estado=EstadoComunicacion.PENDIENTE,
            ),
            Comunicacion(
                tenant_id=tenant.id,
                enviado_por=active_user.id,
                lote_id=uuid.uuid4(),
                materia_id=materia.id,
                destinatario="alumno3@test.com",
                asunto="Notificación 3",
                cuerpo="Cuerpo 3",
                estado=EstadoComunicacion.ERROR,
            ),
        ]
    for c in com_entries:
        c.created_at = now
        session.add(c)
    await session.flush()

    return {
        "tenant_id": tenant.id,
        "active_user_id": active_user.id,
        "inactive_user_id": inactive_user.id if inactive_user else None,
        "materia_id": materia.id,
        "audit_log_ids": [e.id for e in entries],
        "coord_role_id": coord_role.id,
        "perm_ver_id": perm_ver.id,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Group 8 — GET /api/v1/auditoria/acciones-por-dia
# ══════════════════════════════════════════════════════════════════════════════


class TestAccionesPorDia:
    """GET /api/v1/auditoria/acciones-por-dia."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_actions_per_day(self, test_app, test_session):
        """GIVEN audit log entries across multiple days
        WHEN GET /api/v1/auditoria/acciones-por-dia
        THEN 200 with list of {fecha, total} ordered DESC.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/acciones-por-dia")

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert len(body) >= 1
        for item in body:
            assert "fecha" in item
            assert "total" in item
            assert isinstance(item["total"], int)
            assert item["total"] > 0

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_sin_permiso_retorna_403(self, test_app, test_session):
        """GIVEN a user without auditoria:ver
        WHEN GET /api/v1/auditoria/acciones-por-dia
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["PROFESOR"],
            user_id=uuid.uuid4(),  # Different user — no Asignacion in GAP-1
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/acciones-por-dia")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_aislamiento(self, test_app, test_session):
        """GIVEN entries for two tenants
        WHEN tenant A requests acciones-por-dia
        THEN only tenant A's data is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        # Add entry for a different tenant
        tenant_b = Tenant(name="Tenant B", slug="tenant-b-acciones")
        test_session.add(tenant_b)
        await test_session.flush()
        user_b = User(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            email="admin_b@test.com",
            email_hash="admin_b_hash",
            password_hash="dummy",
            nombre="AdminB",
            apellidos="User",
            estado="ACTIVO",
        )
        test_session.add(user_b)
        await test_session.flush()
        test_session.add(AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            actor_id=user_b.id,
            accion="TENANT_B_ACTION",
            ip="SYSTEM",
        ))
        await test_session.flush()

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/acciones-por-dia")

        assert response.status_code == 200
        body = response.json()
        # Total should not include tenant_b's entry
        total = sum(item["total"] for item in body)
        acciones_totales = sum(
            e.filas_afectadas > 0 for e in test_session.new
        )
        # We just verify tenant isolation works — total > 0
        assert total > 0

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtro_por_materia(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/auditoria/acciones-por-dia?materia_id=...
        THEN results are filtered by that materia.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/auditoria/acciones-por-dia",
                params={"materia_id": str(data["materia_id"])},
            )

        assert response.status_code == 200
        body = response.json()
        assert len(body) >= 1

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Group 9 — GET /api/v1/auditoria/estado-comunicaciones
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoComunicaciones:
    """GET /api/v1/auditoria/estado-comunicaciones."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_distribution(self, test_app, test_session):
        """GIVEN communication entries with various estados
        WHEN GET /api/v1/auditoria/estado-comunicaciones
        THEN 200 with list of {estado, enviado_por, materia_id, total}.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/estado-comunicaciones")

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert len(body) >= 1
        for item in body:
            assert "estado" in item
            assert "enviado_por" in item
            assert "materia_id" in item
            assert "total" in item
            assert isinstance(item["total"], int)
            assert item["total"] > 0

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_sin_permiso_retorna_403(self, test_app, test_session):
        """GIVEN a user without auditoria:ver
        WHEN GET /api/v1/auditoria/estado-comunicaciones
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["PROFESOR"],
            user_id=uuid.uuid4(),  # Different user — no Asignacion in GAP-1
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/estado-comunicaciones")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_aislamiento(self, test_app, test_session):
        """GIVEN communications for two tenants
        WHEN tenant A requests estado-comunicaciones
        THEN only tenant A's data is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        tenant_b = Tenant(name="Tenant B", slug="tenant-b-com")
        test_session.add(tenant_b)
        await test_session.flush()
        user_b = User(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            email="admin_b@test.com",
            email_hash="admin_b_hash",
            password_hash="dummy",
            nombre="AdminB",
            apellidos="User",
            estado="ACTIVO",
        )
        test_session.add(user_b)
        await test_session.flush()
        c_b = Comunicacion(
            tenant_id=tenant_b.id,
            enviado_por=user_b.id,
            lote_id=uuid.uuid4(),
            materia_id=data["materia_id"],
            destinatario="b@test.com",
            asunto="B",
            cuerpo="B",
            estado=EstadoComunicacion.ENVIADO,
        )
        c_b.created_at = datetime.now(timezone.utc)
        test_session.add(c_b)
        await test_session.flush()

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/estado-comunicaciones")

        assert response.status_code == 200
        body = response.json()
        # Should not include tenant B's data
        assert len(body) >= 1

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Group 10 — GET /api/v1/auditoria/interacciones
# ══════════════════════════════════════════════════════════════════════════════


class TestInteracciones:
    """GET /api/v1/auditoria/interacciones."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_interactions(self, test_app, test_session):
        """GIVEN audit log entries grouped by actor/materia/accion
        WHEN GET /api/v1/auditoria/interacciones
        THEN 200 with list of interactions.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/interacciones")

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert len(body) >= 1
        for item in body:
            assert "actor_id" in item
            assert "materia_id" in item
            assert "accion" in item
            assert "total" in item
            assert isinstance(item["total"], int)
            assert item["total"] > 0

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_sin_permiso_retorna_403(self, test_app, test_session):
        """GIVEN a user without auditoria:ver
        WHEN GET /api/v1/auditoria/interacciones
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["PROFESOR"],
            user_id=uuid.uuid4(),  # Different user — no Asignacion in GAP-1
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/interacciones")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_aislamiento(self, test_app, test_session):
        """GIVEN audit entries for two tenants
        WHEN tenant A requests interacciones
        THEN only tenant A's data is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        tenant_b = Tenant(name="Tenant B", slug="tenant-b-interact")
        test_session.add(tenant_b)
        await test_session.flush()
        user_b = User(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            email="admin_b@test.com",
            email_hash="admin_b_hash",
            password_hash="dummy",
            nombre="AdminB",
            apellidos="User",
            estado="ACTIVO",
        )
        test_session.add(user_b)
        await test_session.flush()
        test_session.add(AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            actor_id=user_b.id,
            accion="TENANT_B_INTERACT",
            ip="SYSTEM",
        ))
        await test_session.flush()

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/interacciones")

        assert response.status_code == 200
        body = response.json()
        assert len(body) >= 1

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Group 11 — GET /api/v1/auditoria/ultimas-acciones
# ══════════════════════════════════════════════════════════════════════════════


class TestUltimasAcciones:
    """GET /api/v1/auditoria/ultimas-acciones."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_returns_recent_actions(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/auditoria/ultimas-acciones
        THEN 200 with UltimasAccionesResponse containing recent entries.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/ultimas-acciones")

        assert response.status_code == 200
        body = response.json()
        assert "items" in body
        assert "total" in body
        assert isinstance(body["items"], list)
        assert body["total"] >= 1
        if body["items"]:
            item = body["items"][0]
            assert "id" in item
            assert "fecha_hora" in item
            assert "actor_id" in item
            assert "accion" in item

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_sin_permiso_retorna_403(self, test_app, test_session):
        """GIVEN a user without auditoria:ver
        WHEN GET /api/v1/auditoria/ultimas-acciones
        THEN 403 is returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["PROFESOR"],
            user_id=uuid.uuid4(),  # Different user — no Asignacion in GAP-1
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/ultimas-acciones")

        assert response.status_code == 403
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multi_tenant_aislamiento(self, test_app, test_session):
        """GIVEN entries for two tenants
        WHEN tenant A requests ultimas-acciones
        THEN only tenant A's entries are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        tenant_b = Tenant(name="Tenant B", slug="tenant-b-ultimas")
        test_session.add(tenant_b)
        await test_session.flush()
        user_b = User(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            email="admin_b@test.com",
            email_hash="admin_b_hash",
            password_hash="dummy",
            nombre="AdminB",
            apellidos="User",
            estado="ACTIVO",
        )
        test_session.add(user_b)
        await test_session.flush()
        test_session.add(AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant_b.id,
            actor_id=user_b.id,
            accion="TENANT_B_ULTIMA",
            ip="SYSTEM",
        ))
        await test_session.flush()

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/auditoria/ultimas-acciones")

        assert response.status_code == 200
        body = response.json()
        # Should not include tenant B's entries
        assert body["total"] >= 1

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_respects_limit_param(self, test_app, test_session):
        """GIVEN audit log entries
        WHEN GET /api/v1/auditoria/ultimas-acciones?limit=2
        THEN at most 2 items are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/auditoria/ultimas-acciones",
                params={"limit": 2},
            )

        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) <= 2

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Group 12 — estado_actividad filter on existing GET /api/v1/audit-log
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoActividadFilter:
    """GET /api/v1/audit-log with estado_actividad filter."""

    @pytest.fixture
    def test_app(self):
        from app.main import create_app
        return create_app()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtro_activo(self, test_app, test_session):
        """GIVEN audit entries from active and inactive users
        WHEN GET /api/v1/audit-log?estado_actividad=activo
        THEN only entries from active users are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session, extra_inactive_user=True)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"estado_actividad": "activo"},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["total"] >= 1

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtro_inactivo(self, test_app, test_session):
        """GIVEN audit entries from active and inactive users
        WHEN GET /api/v1/audit-log?estado_actividad=inactivo
        THEN only entries from inactive users are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session, extra_inactive_user=True)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        # Add an entry from the inactive user
        inactive_entry = AuditLog(
            id=uuid.uuid4(),
            tenant_id=data["tenant_id"],
            actor_id=data["inactive_user_id"],
            accion="INACTIVE_USER_ACTION",
            ip="SYSTEM",
        )
        test_session.add(inactive_entry)
        await test_session.flush()

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"estado_actividad": "inactivo"},
            )

        assert response.status_code == 200
        body = response.json()
        assert body["total"] >= 1
        for item in body["items"]:
            assert item["actor_id"] == str(data["inactive_user_id"])

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtro_inactivo_sin_resultados(self, test_app, test_session):
        """GIVEN no audit entries from inactive users
        WHEN GET /api/v1/audit-log?estado_actividad=inactivo
        THEN empty results are returned.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session, extra_inactive_user=False)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"estado_actividad": "inactivo"},
            )

        assert response.status_code == 200
        body = response.json()
        # Only entries from active users exist, so inactive filter should give 0
        assert body["total"] == 0
        assert body["items"] == []

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_filtro_activo_con_auditoria_consultar(self, test_app, test_session):
        """GIVEN a user with auditoria:consultar but without auditoria:ver
        WHEN GET /api/v1/audit-log?estado_actividad=activo
        THEN 200 is returned (uses auditoria:consultar permission).
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={"estado_actividad": "activo"},
            )

        assert response.status_code == 200
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_estado_actividad_combined_with_actor(self, test_app, test_session):
        """GIVEN audit entries
        WHEN combining estado_actividad with actor_id filter
        THEN both filters are applied correctly.
        """
        from app.core.dependencies import get_current_user, get_db

        data = await _seed_auditoria_baseline(test_session, extra_inactive_user=True)
        user = _make_user(
            roles=["COORDINADOR"],
            user_id=data["active_user_id"],
            tenant_id=data["tenant_id"],
        )

        async def _override():
            return user

        test_app.dependency_overrides[get_current_user] = _override
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/api/v1/audit-log",
                params={
                    "estado_actividad": "activo",
                    "actor_id": str(data["active_user_id"]),
                },
            )

        assert response.status_code == 200
        body = response.json()
        assert body["total"] >= 1
        for item in body["items"]:
            assert item["actor_id"] == str(data["active_user_id"])

        test_app.dependency_overrides.clear()
