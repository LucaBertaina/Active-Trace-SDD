"""Integration tests for RBAC catalog router — GET /roles, /permisos, etc.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

All tests use a real database with seed data and a test app with dependency
overrides for authentication. Uses ``AsyncClient`` to avoid event loop
conflicts between ``TestClient`` and async DB fixtures.
"""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

# Import models so Base.metadata registers their tables for DDL setup
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol import Rol  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402

from app.schemas.auth import CurrentUser


# ══════════════════════════════════════════════════════════════════════════════
# Shared fixtures and helpers
# ══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def test_app():
    """Create a full app instance with the RBAC router wired."""
    from app.main import create_app
    from app.api.v1.routers.roles import router as roles_router

    app = create_app()
    app.include_router(roles_router, prefix="/api/v1")
    return app


def _make_user(roles: list[str] | None = None) -> CurrentUser:
    """Create a CurrentUser for testing."""
    return CurrentUser(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        roles=roles or ["ADMIN"],
        email="admin@test.com",
        nombre="Admin",
        apellidos="Test",
    )


async def _seed_test_data(session) -> dict:
    """Seed minimal test data and return key IDs."""
    admin = Rol(nombre="ADMIN", descripcion="Administrador")
    profe = Rol(nombre="PROFESOR", descripcion="Profesor")
    alumno = Rol(nombre="ALUMNO", descripcion="Alumno")
    session.add_all([admin, profe, alumno])
    await session.flush()

    p_estado = Permiso(codigo="estado:ver", modulo="estado", accion="ver", descripcion="Ver estado")
    p_calificaciones = Permiso(
        codigo="calificaciones:importar",
        modulo="calificaciones",
        accion="importar",
        descripcion="Importar calificaciones",
    )
    p_avisos = Permiso(
        codigo="avisos:confirmar", modulo="avisos", accion="confirmar", descripcion="Confirmar avisos"
    )
    session.add_all([p_estado, p_calificaciones, p_avisos])
    await session.flush()

    session.add_all([
        RolPermiso(rol_id=admin.id, permiso_id=p_estado.id, alcance="global"),
        RolPermiso(rol_id=admin.id, permiso_id=p_calificaciones.id, alcance="global"),
        RolPermiso(rol_id=admin.id, permiso_id=p_avisos.id, alcance="global"),
        RolPermiso(rol_id=profe.id, permiso_id=p_calificaciones.id, alcance="propio"),
        RolPermiso(rol_id=alumno.id, permiso_id=p_estado.id, alcance="global"),
    ])
    await session.flush()

    return {
        "admin_id": admin.id,
        "profe_id": profe.id,
        "alumno_id": alumno.id,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 7.1 — RBAC Router RED: Integration tests
# ══════════════════════════════════════════════════════════════════════════════


class TestRolesEndpoint:
    """Integration tests for GET /api/v1/roles."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_roles_returns_all_roles(self, test_app, test_session):
        """GIVEN seeded roles in the database
        WHEN GET /api/v1/roles is called with an authenticated user
        THEN a list of roles is returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/roles")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        nombres = {r["nombre"] for r in data}
        assert "ADMIN" in nombres
        assert "PROFESOR" in nombres
        assert "ALUMNO" in nombres
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_roles_returns_401_without_auth(self, test_app):
        """GIVEN no authentication
        WHEN GET /api/v1/roles is called
        THEN 401 is returned."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/roles")

        assert response.status_code == 401


class TestRoleByIdEndpoint:
    """Integration tests for GET /api/v1/roles/{id}."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_role_by_id_returns_role_with_permisos(
        self, test_app, test_session,
    ):
        """GIVEN a seeded role with permissions
        WHEN GET /api/v1/roles/{id} is called
        THEN the role detail with permisos is returned."""
        from app.core.dependencies import get_current_user, get_db

        ids = await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/roles/{ids['admin_id']}")

        assert response.status_code == 200
        data = response.json()
        assert data["nombre"] == "ADMIN"
        assert "permisos" in data
        assert isinstance(data["permisos"], list)
        assert len(data["permisos"]) > 0
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_role_by_id_returns_404_for_invalid_uuid(
        self, test_app, test_session,
    ):
        """GIVEN a non-existent role UUID
        WHEN GET /api/v1/roles/{id} is called
        THEN 404 is returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        missing_id = uuid.uuid4()
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/roles/{missing_id}")

        assert response.status_code == 404
        test_app.dependency_overrides.clear()


class TestPermisosEndpoint:
    """Integration tests for GET /api/v1/permisos."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_permisos_returns_all(self, test_app, test_session):
        """GIVEN seeded permissions in the database
        WHEN GET /api/v1/permisos is called
        THEN a list of all permissions is returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/permisos")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        codigos = {p["codigo"] for p in data}
        assert "estado:ver" in codigos
        assert "calificaciones:importar" in codigos
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_permisos_filters_by_modulo(self, test_app, test_session):
        """GIVEN seeded permissions in multiple modules
        WHEN GET /api/v1/permisos?modulo=estado is called
        THEN only permissions in the estado module are returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/permisos?modulo=estado")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        for p in data:
            assert p["modulo"] == "estado"
        test_app.dependency_overrides.clear()


class TestRolePermisosEndpoint:
    """Integration tests for GET /api/v1/roles/{id}/permisos."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_role_permisos_includes_alcance(self, test_app, test_session):
        """GIVEN a role with assigned permissions
        WHEN GET /api/v1/roles/{id}/permisos is called
        THEN the response includes alcance for each permission."""
        from app.core.dependencies import get_current_user, get_db

        ids = await _seed_test_data(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(f"/api/v1/roles/{ids['admin_id']}/permisos")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for permiso in data:
            assert "alcance" in permiso
            assert permiso["alcance"] in ("propio", "global")
        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 9.1 — E2E: Seed data verification via API
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_full_matrix_for_e2e(session) -> dict:
    """Seed the complete RBAC matrix matching migration 003.

    Returns dict mapping role names to their UUIDs.
    """

    # ── Permission definitions ─────────────────────────────────
    ALL_PERMISOS = [
        ("estado:ver", "estado", "ver", "Ver estado académico propio"),
        ("evaluaciones:reservar", "evaluaciones", "reservar", "Reservar instancia de evaluación"),
        ("avisos:confirmar", "avisos", "confirmar", "Confirmar avisos (acknowledgment)"),
        ("calificaciones:importar", "calificaciones", "importar", "Importar calificaciones"),
        ("atrasados:ver", "atrasados", "ver", "Ver alumnos atrasados"),
        ("correccion:detectar", "correccion", "detectar", "Detectar entregas sin corregir"),
        ("comunicacion:enviar", "comunicacion", "enviar", "Enviar comunicaciones a alumnos"),
        ("comunicacion:aprobar", "comunicacion", "aprobar", "Aprobar comunicaciones masivas"),
        ("encuentros:gestionar", "encuentros", "gestionar", "Gestionar encuentros"),
        ("guardias:registrar", "guardias", "registrar", "Registrar guardias"),
        ("tareas:gestionar", "tareas", "gestionar", "Gestionar tareas internas"),
        ("avisos:publicar", "avisos", "publicar", "Publicar avisos"),
        ("equipos:asignar", "equipos", "asignar", "Gestionar equipos docentes"),
        ("estructura:gestionar", "estructura", "gestionar", "Gestionar estructura académica"),
        ("usuarios:gestionar", "usuarios", "gestionar", "Gestionar usuarios del tenant"),
        ("auditoria:ver", "auditoria", "ver", "Ver auditoría"),
        ("liquidaciones:grilla", "liquidaciones", "grilla", "Operar grilla salarial"),
        ("liquidaciones:calcular", "liquidaciones", "calcular", "Calcular/cerrar liquidaciones"),
        ("liquidaciones:facturas", "liquidaciones", "facturas", "Gestionar facturas"),
        ("tenant:configurar", "tenant", "configurar", "Configurar el tenant"),
    ]

    ALL_ROLES = [
        ("ALUMNO", "Estudiante que cursa materias"),
        ("TUTOR", "Auxiliar / ayudante de cátedra"),
        ("PROFESOR", "Docente a cargo de una o más comisiones"),
        ("COORDINADOR", "Responsable de un conjunto de materias o de una cohorte"),
        ("NEXO", "Rol de articulación / enlace transversal"),
        ("ADMIN", "Administrador del sistema dentro del tenant"),
        ("FINANZAS", "Responsable de liquidaciones y honorarios"),
    ]

    ROL_PERMISOS_E2E = [
        ("ALUMNO", "estado:ver", "global"),
        ("ALUMNO", "evaluaciones:reservar", "global"),
        ("ALUMNO", "avisos:confirmar", "global"),
        ("TUTOR", "avisos:confirmar", "global"),
        ("TUTOR", "atrasados:ver", "global"),
        ("TUTOR", "correccion:detectar", "global"),
        ("TUTOR", "encuentros:gestionar", "global"),
        ("TUTOR", "guardias:registrar", "propio"),
        ("PROFESOR", "avisos:confirmar", "global"),
        ("PROFESOR", "calificaciones:importar", "propio"),
        ("PROFESOR", "atrasados:ver", "propio"),
        ("PROFESOR", "correccion:detectar", "propio"),
        ("PROFESOR", "comunicacion:enviar", "propio"),
        ("PROFESOR", "encuentros:gestionar", "propio"),
        ("PROFESOR", "guardias:registrar", "propio"),
        ("PROFESOR", "tareas:gestionar", "propio"),
        ("COORDINADOR", "avisos:confirmar", "global"),
        ("COORDINADOR", "calificaciones:importar", "global"),
        ("COORDINADOR", "atrasados:ver", "global"),
        ("COORDINADOR", "correccion:detectar", "global"),
        ("COORDINADOR", "comunicacion:enviar", "global"),
        ("COORDINADOR", "comunicacion:aprobar", "global"),
        ("COORDINADOR", "encuentros:gestionar", "global"),
        ("COORDINADOR", "guardias:registrar", "global"),
        ("COORDINADOR", "tareas:gestionar", "global"),
        ("COORDINADOR", "avisos:publicar", "global"),
        ("COORDINADOR", "equipos:asignar", "global"),
        ("COORDINADOR", "auditoria:ver", "propio"),
        ("ADMIN", "avisos:confirmar", "global"),
        ("ADMIN", "calificaciones:importar", "global"),
        ("ADMIN", "atrasados:ver", "global"),
        ("ADMIN", "correccion:detectar", "global"),
        ("ADMIN", "comunicacion:enviar", "global"),
        ("ADMIN", "comunicacion:aprobar", "global"),
        ("ADMIN", "encuentros:gestionar", "global"),
        ("ADMIN", "guardias:registrar", "global"),
        ("ADMIN", "tareas:gestionar", "global"),
        ("ADMIN", "avisos:publicar", "global"),
        ("ADMIN", "equipos:asignar", "global"),
        ("ADMIN", "estructura:gestionar", "global"),
        ("ADMIN", "usuarios:gestionar", "global"),
        ("ADMIN", "auditoria:ver", "global"),
        ("ADMIN", "tenant:configurar", "global"),
        ("FINANZAS", "avisos:confirmar", "global"),
        ("FINANZAS", "auditoria:ver", "global"),
        ("FINANZAS", "liquidaciones:grilla", "global"),
        ("FINANZAS", "liquidaciones:calcular", "global"),
        ("FINANZAS", "liquidaciones:facturas", "global"),
    ]

    # Create roles
    role_ids = {}
    for nombre, descripcion in ALL_ROLES:
        rol = Rol(nombre=nombre, descripcion=descripcion)
        session.add(rol)
    await session.flush()

    from sqlalchemy import select
    result = await session.execute(select(Rol))
    for rol in result.unique().scalars().all():
        role_ids[rol.nombre] = rol.id

    # Create permissions
    permiso_ids = {}
    for codigo, modulo, accion, descripcion in ALL_PERMISOS:
        p = Permiso(codigo=codigo, modulo=modulo, accion=accion, descripcion=descripcion)
        session.add(p)
    await session.flush()

    result = await session.execute(select(Permiso))
    for permiso in result.unique().scalars().all():
        permiso_ids[permiso.codigo] = permiso.id

    # Assign RolPermiso
    for role_name, permiso_codigo, alcance in ROL_PERMISOS_E2E:
        rp = RolPermiso(
            rol_id=role_ids[role_name],
            permiso_id=permiso_ids[permiso_codigo],
            alcance=alcance,
        )
        session.add(rp)
    await session.flush()

    return role_ids


EXPECTED_PERMISOS_COUNT_BY_ROLE = {
    "ALUMNO": 3,
    "TUTOR": 5,
    "PROFESOR": 8,
    "COORDINADOR": 12,
    "NEXO": 0,
    "ADMIN": 15,
    "FINANZAS": 5,
}


class TestE2ESeedDataVerification:
    """9.1 — Verify seed data counts via API endpoints."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_api_returns_seven_roles(self, test_app, test_session):
        """GIVEN full seed matrix loaded
        WHEN GET /api/v1/roles is called
        THEN 7 roles are returned."""
        from app.core.dependencies import get_current_user, get_db

        role_ids = await _seed_full_matrix_for_e2e(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/roles")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 7, f"Expected 7 roles, got {len(data)}"

        # Verify all 7 expected role names are present
        nombres = {r["nombre"] for r in data}
        for name in EXPECTED_PERMISOS_COUNT_BY_ROLE:
            assert name in nombres, f"Role {name} missing from API response"

        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_api_returns_twenty_permissions(self, test_app, test_session):
        """GIVEN full seed matrix loaded
        WHEN GET /api/v1/permisos is called
        THEN 20 permissions are returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_full_matrix_for_e2e(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/permisos")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 20, f"Expected 20 permissions, got {len(data)}"
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_each_role_has_correct_permission_count_via_api(
        self, test_app, test_session,
    ):
        """GIVEN full seed matrix loaded
        WHEN GET /api/v1/roles/{id}/permisos is called for each role
        THEN the count matches the expected matrix."""
        from app.core.dependencies import get_current_user, get_db

        role_ids = await _seed_full_matrix_for_e2e(test_session)
        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for role_name, expected_count in EXPECTED_PERMISOS_COUNT_BY_ROLE.items():
                rol_id = role_ids[role_name]
                response = await client.get(f"/api/v1/roles/{rol_id}/permisos")
                assert response.status_code == 200, f"Failed for role {role_name}"
                data = response.json()
                assert len(data) == expected_count, (
                    f"{role_name}: expected {expected_count} permissions via API, "
                    f"got {len(data)}"
                )

        test_app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 9.2 — E2E: User with multiple roles gets union of permissions
# ══════════════════════════════════════════════════════════════════════════════


class TestMultiRoleUnion:
    """9.2 — Union of permissions from multiple roles."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_profesor_y_coordinador_union(self, test_session):
        """GIVEN a user with PROFESOR and COORDINADOR roles
        WHEN resolve_effective_permissions is called
        THEN permissions from BOTH roles are returned."""
        from app.services.permiso_service import resolve_effective_permissions
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        # Need to seed PROFESOR and COORDINADOR roles with their permissions
        role_ids = {}
        for nombre in ["PROFESOR", "COORDINADOR", "ADMIN"]:
            rol = Rol(nombre=nombre, descripcion=nombre)
            test_session.add(rol)
        await test_session.flush()

        from sqlalchemy import select
        result = await test_session.execute(select(Rol))
        for rol in result.unique().scalars().all():
            role_ids[rol.nombre] = rol.id

        # Seed needed permissions
        p_avisos = Permiso(codigo="avisos:confirmar", modulo="avisos", accion="confirmar", descripcion="Confirmar")
        p_calif = Permiso(codigo="calificaciones:importar", modulo="calificaciones", accion="importar", descripcion="Importar")
        p_atrasados = Permiso(codigo="atrasados:ver", modulo="atrasados", accion="ver", descripcion="Ver")
        p_correccion = Permiso(codigo="correccion:detectar", modulo="correccion", accion="detectar", descripcion="Detectar")
        p_comunicacion = Permiso(codigo="comunicacion:enviar", modulo="comunicacion", accion="enviar", descripcion="Enviar")
        p_comunicacion_aprobar = Permiso(codigo="comunicacion:aprobar", modulo="comunicacion", accion="aprobar", descripcion="Aprobar")
        p_encuentros = Permiso(codigo="encuentros:gestionar", modulo="encuentros", accion="gestionar", descripcion="Gestionar")
        p_guardias = Permiso(codigo="guardias:registrar", modulo="guardias", accion="registrar", descripcion="Registrar")
        p_tareas = Permiso(codigo="tareas:gestionar", modulo="tareas", accion="gestionar", descripcion="Gestionar")
        p_avisos_publicar = Permiso(codigo="avisos:publicar", modulo="avisos", accion="publicar", descripcion="Publicar")
        p_equipos = Permiso(codigo="equipos:asignar", modulo="equipos", accion="asignar", descripcion="Asignar")
        p_auditoria = Permiso(codigo="auditoria:ver", modulo="auditoria", accion="ver", descripcion="Ver")
        p_tenant = Permiso(codigo="tenant:configurar", modulo="tenant", accion="configurar", descripcion="Configurar")

        test_session.add_all([
            p_avisos, p_calif, p_atrasados, p_correccion, p_comunicacion,
            p_comunicacion_aprobar, p_encuentros, p_guardias, p_tareas,
            p_avisos_publicar, p_equipos, p_auditoria, p_tenant,
        ])
        await test_session.flush()

        # PROFESOR permissions (8)
        test_session.add_all([
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_avisos.id, alcance="global"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_calif.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_atrasados.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_correccion.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_comunicacion.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_encuentros.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_guardias.id, alcance="propio"),
            RolPermiso(rol_id=role_ids["PROFESOR"], permiso_id=p_tareas.id, alcance="propio"),
        ])

        # COORDINADOR permissions (12)
        test_session.add_all([
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_avisos.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_calif.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_atrasados.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_correccion.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_comunicacion.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_comunicacion_aprobar.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_encuentros.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_guardias.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_tareas.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_avisos_publicar.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_equipos.id, alcance="global"),
            RolPermiso(rol_id=role_ids["COORDINADOR"], permiso_id=p_auditoria.id, alcance="propio"),
        ])

        # ADMIN permissions (just one unique one)
        test_session.add_all([
            RolPermiso(rol_id=role_ids["ADMIN"], permiso_id=p_tenant.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(
            test_session, ["PROFESOR", "COORDINADOR"], request,
        )

        # Should have permissions from BOTH roles
        # PROFESOR contributes: avisos:confirmar, calificaciones:importar,
        #   atrasados:ver, correccion:detectar, comunicacion:enviar,
        #   encuentros:gestionar, guardias:registrar, tareas:gestionar
        # COORDINADOR contributes additionally: comunicacion:aprobar,
        #   avisos:publicar, equipos:asignar, auditoria:ver
        # Total unique: 12 (the COORDINADOR count minus overlapping)
        expected_from_both = {
            "avisos:confirmar", "calificaciones:importar",
            "atrasados:ver", "correccion:detectar", "comunicacion:enviar",
            "comunicacion:aprobar", "encuentros:gestionar", "guardias:registrar",
            "tareas:gestionar", "avisos:publicar", "equipos:asignar",
            "auditoria:ver",
        }
        assert result == expected_from_both, (
            f"Expected union of PROFESOR+COORDINADOR permissions, got {result}"
        )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_admin_only_permission_not_in_union(self, test_session):
        """GIVEN a user with PROFESOR and COORDINADOR roles
        WHEN resolve_effective_permissions is called
        THEN a permission unique to ADMIN (e.g. tenant:configurar) is NOT present."""
        from app.services.permiso_service import resolve_effective_permissions
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        # Same setup as above but simpler — just verify ADMIN-only perm excluded
        profe = Rol(nombre="PROFESOR", descripcion="Profesor")
        coord = Rol(nombre="COORDINADOR", descripcion="Coordinador")
        admin = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add_all([profe, coord, admin])
        await test_session.flush()

        p_avisos = Permiso(codigo="avisos:confirmar", modulo="avisos", accion="confirmar", descripcion="Confirmar")
        p_tenant = Permiso(codigo="tenant:configurar", modulo="tenant", accion="configurar", descripcion="Configurar")
        test_session.add_all([p_avisos, p_tenant])
        await test_session.flush()

        test_session.add_all([
            RolPermiso(rol_id=profe.id, permiso_id=p_avisos.id, alcance="global"),
            RolPermiso(rol_id=coord.id, permiso_id=p_avisos.id, alcance="global"),
            RolPermiso(rol_id=admin.id, permiso_id=p_tenant.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(
            test_session, ["PROFESOR", "COORDINADOR"], request,
        )
        assert "tenant:configurar" not in result, (
            "ADMIN-only permission should NOT be in PROFESOR+COORDINADOR union"
        )
        assert result == {"avisos:confirmar"}, (
            f"Expected only avisos:confirmar, got {result}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# 9.3 — E2E: Protected endpoint returns 200/403/401
# ══════════════════════════════════════════════════════════════════════════════


class TestProtectedEndpoint:
    """9.3 — End-to-end protected endpoint with require_permission guard."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_with_permission_returns_200(self, test_app, test_session):
        """GIVEN an authenticated user WITH the required permission
        WHEN a protected endpoint is called
        THEN 200 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission
        from fastapi import Depends

        # Seed the permission AND assign it to a role
        from sqlalchemy import select

        p = Permiso(codigo="test:endpoint", modulo="test", accion="endpoint", descripcion="Test")
        test_session.add(p)
        await test_session.flush()

        # Create an ADMIN role with this permission assigned
        admin_rol = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(admin_rol)
        await test_session.flush()
        test_session.add(RolPermiso(rol_id=admin_rol.id, permiso_id=p.id, alcance="global"))
        await test_session.flush()

        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        async def _override_get_db():
            return test_session

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = _override_get_db

        # Register a protected endpoint on the test app
        @test_app.get("/test-protected-e2e")
        async def protected_endpoint(
            _=Depends(require_permission("test:endpoint")),
        ):
            return {"message": "allowed"}

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/test-protected-e2e")

        assert response.status_code == 200, (
            f"Expected 200 for user WITH permission, got {response.status_code}"
        )
        assert response.json() == {"message": "allowed"}
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_user_without_permission_returns_403(self, test_app, test_session):
        """GIVEN an authenticated user WITHOUT the required permission
        WHEN a protected endpoint is called
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission
        from fastapi import Depends

        p = Permiso(codigo="test:restricted", modulo="test", accion="restricted", descripcion="Restricted")
        test_session.add(p)
        await test_session.flush()

        user = _make_user(roles=["ALUMNO"])

        async def _override_current_user():
            return user

        async def _override_get_db():
            return test_session

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = _override_get_db

        @test_app.get("/test-restricted")
        async def restricted_endpoint(
            _=Depends(require_permission("test:restricted")),
        ):
            return {"message": "allowed"}

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/test-restricted")

        assert response.status_code == 403, (
            f"Expected 403 for user WITHOUT permission, got {response.status_code}"
        )
        test_app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_unauthenticated_returns_401(self, test_app):
        """GIVEN no authentication
        WHEN a protected endpoint is called
        THEN 401 is returned."""
        from app.core.dependencies import require_permission
        from fastapi import Depends

        @test_app.get("/test-protected-401")
        async def protected_endpoint(
            _=Depends(require_permission("test:any")),
        ):
            return {"message": "allowed"}

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/test-protected-401")

        assert response.status_code == 401, (
            f"Expected 401 for unauthenticated, got {response.status_code}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# 9.4 — E2E: Catalog endpoints are readable by any authenticated user
# ══════════════════════════════════════════════════════════════════════════════


class TestCatalogAccessibility:
    """9.4 — Any authenticated user can read the RBAC catalog."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_roles_catalog_accessible_by_alumno(self, test_app, test_session):
        """GIVEN an authenticated ALUMNO user
        WHEN GET /api/v1/roles is called
        THEN 200 is returned (catalog is public to any authenticated user)."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["ALUMNO"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/roles")

        assert response.status_code == 200, (
            f"Expected 200 for ALUMNO accessing roles, got {response.status_code}"
        )
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_permisos_catalog_accessible_by_tutor(self, test_app, test_session):
        """GIVEN an authenticated TUTOR user
        WHEN GET /api/v1/permisos is called
        THEN 200 is returned."""
        from app.core.dependencies import get_current_user, get_db

        await _seed_test_data(test_session)
        user = _make_user(roles=["TUTOR"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/permisos")

        assert response.status_code == 200, (
            f"Expected 200 for TUTOR accessing permisos, got {response.status_code}"
        )
        test_app.dependency_overrides.clear()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_roles_returns_401_without_auth(self, test_app):
        """GIVEN no authentication
        WHEN GET /api/v1/roles is called
        THEN 401 is returned (unauthenticated users cannot access catalog)."""
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/roles")

        assert response.status_code == 401

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_permisos_supports_modulo_filter(self, test_app, test_session):
        """GIVEN permissions exist in multiple modules
        WHEN GET /api/v1/permisos?modulo=auditoria is called
        THEN only permissions in that module are returned."""
        from app.core.dependencies import get_current_user, get_db
        from sqlalchemy import select

        ids = await _seed_test_data(test_session)
        # Add an extra permission in a different module
        p_auditoria = Permiso(
            codigo="auditoria:ver", modulo="auditoria", accion="ver",
            descripcion="Ver auditoría",
        )
        test_session.add(p_auditoria)
        await test_session.flush()

        # Assign to ADMIN role so it appears in the catalog
        admin_id = ids["admin_id"]
        test_session.add(RolPermiso(rol_id=admin_id, permiso_id=p_auditoria.id, alcance="global"))
        await test_session.flush()

        user = _make_user(roles=["ADMIN"])

        async def _override_current_user():
            return user

        test_app.dependency_overrides[get_current_user] = _override_current_user
        test_app.dependency_overrides[get_db] = lambda: test_session

        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/permisos?modulo=auditoria")

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1, "Expected at least 1 permission in auditoria module"
        for p in data:
            assert p["modulo"] == "auditoria", (
                f"Expected modulo=auditoria, got {p['modulo']}"
            )
        test_app.dependency_overrides.clear()
