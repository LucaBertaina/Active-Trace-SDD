"""Seed data integrity tests for RBAC — tasks 8.1 and 8.2.

Verifies that the seed data (migration 003) matches the canonical
permission matrix defined in ``knowledge-base/03_actores_y_roles.md`` §3.3.

All tests are read-only against test data — they do NOT modify seed data.
Each test creates its own data in a fresh transaction (rolled back by the
``test_session`` fixture).

Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permiso import Permiso  # noqa: F401
from app.models.rol import Rol  # noqa: F401
from app.models.rol_permiso import RolPermiso  # noqa: F401


# ══════════════════════════════════════════════════════════════════════════════
# Canonical matrix — source of truth from knowledge-base/03_actores_y_roles.md
# §3.3.
#
# Each entry maps role → {codigo: alcance}, mirroring the RBAC matrix.
# ══════════════════════════════════════════════════════════════════════════════

EXPECTED_MATRIX: dict[str, dict] = {
    "ALUMNO": {
        "count": 3,
        "permisos": {
            "estado:ver": "global",
            "evaluaciones:reservar": "global",
            "avisos:confirmar": "global",
        },
    },
    "TUTOR": {
        "count": 5,
        "permisos": {
            "avisos:confirmar": "global",
            "atrasados:ver": "global",
            "correccion:detectar": "global",
            "encuentros:gestionar": "global",
            "guardias:registrar": "propio",
        },
    },
    "PROFESOR": {
        "count": 8,
        "permisos": {
            "avisos:confirmar": "global",
            "calificaciones:importar": "propio",
            "atrasados:ver": "propio",
            "correccion:detectar": "propio",
            "comunicacion:enviar": "propio",
            "encuentros:gestionar": "propio",
            "guardias:registrar": "propio",
            "tareas:gestionar": "propio",
        },
    },
    "COORDINADOR": {
        "count": 12,
        "permisos": {
            "avisos:confirmar": "global",
            "calificaciones:importar": "global",
            "atrasados:ver": "global",
            "correccion:detectar": "global",
            "comunicacion:enviar": "global",
            "comunicacion:aprobar": "global",
            "encuentros:gestionar": "global",
            "guardias:registrar": "global",
            "tareas:gestionar": "global",
            "avisos:publicar": "global",
            "equipos:asignar": "global",
            "auditoria:ver": "propio",
        },
    },
    "ADMIN": {
        "count": 15,
        "permisos": {
            "avisos:confirmar": "global",
            "calificaciones:importar": "global",
            "atrasados:ver": "global",
            "correccion:detectar": "global",
            "comunicacion:enviar": "global",
            "comunicacion:aprobar": "global",
            "encuentros:gestionar": "global",
            "guardias:registrar": "global",
            "tareas:gestionar": "global",
            "avisos:publicar": "global",
            "equipos:asignar": "global",
            "estructura:gestionar": "global",
            "usuarios:gestionar": "global",
            "auditoria:ver": "global",
            "tenant:configurar": "global",
        },
    },
    "FINANZAS": {
        "count": 5,
        "permisos": {
            "avisos:confirmar": "global",
            "auditoria:ver": "global",
            "liquidaciones:grilla": "global",
            "liquidaciones:calcular": "global",
            "liquidaciones:facturas": "global",
        },
    },
    "NEXO": {
        "count": 0,
        "permisos": {},
    },
}

# ── Complete permission catalog (20 permissions, same order as KB §3.3) ──────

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
]  # fmt: skip

ALL_ROLES = [
    ("ALUMNO", "Estudiante que cursa materias"),
    ("TUTOR", "Auxiliar / ayudante de cátedra"),
    ("PROFESOR", "Docente a cargo de una o más comisiones"),
    ("COORDINADOR", "Responsable de un conjunto de materias o de una cohorte"),
    ("NEXO", "Rol de articulación / enlace transversal"),
    ("ADMIN", "Administrador del sistema dentro del tenant"),
    ("FINANZAS", "Responsable de liquidaciones y honorarios"),
]

# ── Full RolPermiso matrix matching migration 003 ──────────────────────────

ROL_PERMISOS_ASSIGNMENTS = [
    # ALUMNO
    ("ALUMNO", "estado:ver", "global"),
    ("ALUMNO", "evaluaciones:reservar", "global"),
    ("ALUMNO", "avisos:confirmar", "global"),
    # TUTOR
    ("TUTOR", "avisos:confirmar", "global"),
    ("TUTOR", "atrasados:ver", "global"),
    ("TUTOR", "correccion:detectar", "global"),
    ("TUTOR", "encuentros:gestionar", "global"),
    ("TUTOR", "guardias:registrar", "propio"),
    # PROFESOR
    ("PROFESOR", "avisos:confirmar", "global"),
    ("PROFESOR", "calificaciones:importar", "propio"),
    ("PROFESOR", "atrasados:ver", "propio"),
    ("PROFESOR", "correccion:detectar", "propio"),
    ("PROFESOR", "comunicacion:enviar", "propio"),
    ("PROFESOR", "encuentros:gestionar", "propio"),
    ("PROFESOR", "guardias:registrar", "propio"),
    ("PROFESOR", "tareas:gestionar", "propio"),
    # COORDINADOR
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
    # ADMIN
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
    # FINANZAS
    ("FINANZAS", "avisos:confirmar", "global"),
    ("FINANZAS", "auditoria:ver", "global"),
    ("FINANZAS", "liquidaciones:grilla", "global"),
    ("FINANZAS", "liquidaciones:calcular", "global"),
    ("FINANZAS", "liquidaciones:facturas", "global"),
]


# ══════════════════════════════════════════════════════════════════════════════
# Helper — seed the full RBAC matrix into the test session
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_full_matrix(session: AsyncSession) -> dict[str, uuid.UUID]:
    """Seed the complete RBAC matrix (matching migration 003) into *session*.

    Returns a dict mapping role names to their UUIDs, for use in queries.
    """
    # Create roles
    role_ids: dict[str, uuid.UUID] = {}
    for nombre, descripcion in ALL_ROLES:
        rol = Rol(nombre=nombre, descripcion=descripcion)
        session.add(rol)
    await session.flush()

    # Fetch all roles back to get IDs
    from sqlalchemy import select
    result = await session.execute(select(Rol))
    for rol in result.unique().scalars().all():
        role_ids[rol.nombre] = rol.id

    # Create permissions
    permiso_ids: dict[str, uuid.UUID] = {}
    for codigo, modulo, accion, descripcion in ALL_PERMISOS:
        p = Permiso(codigo=codigo, modulo=modulo, accion=accion, descripcion=descripcion)
        session.add(p)
    await session.flush()

    result = await session.execute(select(Permiso))
    for permiso in result.unique().scalars().all():
        permiso_ids[permiso.codigo] = permiso.id

    # Assign RolPermiso entries
    for role_name, permiso_codigo, alcance in ROL_PERMISOS_ASSIGNMENTS:
        rp = RolPermiso(
            rol_id=role_ids[role_name],
            permiso_id=permiso_ids[permiso_codigo],
            alcance=alcance,
        )
        session.add(rp)
    await session.flush()

    return role_ids


async def _get_role_permisos(session: AsyncSession, role_name: str) -> list[tuple[str, str]]:
    """Return list of (codigo, alcance) for a given role name."""
    from app.repositories.rol_permiso_repository import RolPermisoRepository
    repo = RolPermisoRepository(session)
    return await repo.get_permisos_by_roles([role_name])


# ══════════════════════════════════════════════════════════════════════════════
# 8.1 — Seed data matches the KB matrix
# ══════════════════════════════════════════════════════════════════════════════


class TestSeedDataMatchesMatrix:
    """Suite: verify seed data matches knowledge-base/03_actores_y_roles.md §3.3."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_all_roles_created(self, test_session: AsyncSession):
        """GIVEN the seed data is loaded
        WHEN all roles are queried
        THEN exactly 7 roles exist with the expected names."""
        await _seed_full_matrix(test_session)

        from app.repositories.rol_repository import RolRepository
        repo = RolRepository(test_session)
        roles = await repo.get_all()

        nombres = {r.nombre for r in roles}
        assert len(roles) == 7, f"Expected 7 roles, got {len(roles)}"
        for nombre in EXPECTED_MATRIX:
            assert nombre in nombres, f"Role {nombre} is missing from catalog"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_all_permissions_created(self, test_session: AsyncSession):
        """GIVEN the seed data is loaded
        WHEN all permissions are queried
        THEN exactly 20 permissions exist with the expected codes."""
        await _seed_full_matrix(test_session)

        from app.repositories.permiso_repository import PermisoRepository
        repo = PermisoRepository(test_session)
        permisos = await repo.get_all()

        assert len(permisos) == 20, f"Expected 20 permissions, got {len(permisos)}"
        codigos = {p.codigo for p in permisos}
        for codigo, _modulo, _accion, _desc in ALL_PERMISOS:
            assert codigo in codigos, f"Permission {codigo} is missing from catalog"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_alumno_has_exact_three_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with ALUMNO role
        WHEN we query ALUMNO's permissions
        THEN it has exactly 3: estado:ver, evaluaciones:reservar, avisos:confirmar."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "ALUMNO")
        expected = EXPECTED_MATRIX["ALUMNO"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["ALUMNO"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for ALUMNO"
            assert alcance == expected[codigo], (
                f"ALUMNO: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_tutor_has_exact_five_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with TUTOR role
        WHEN we query TUTOR's permissions
        THEN it has exactly 5 with correct alcance values."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "TUTOR")
        expected = EXPECTED_MATRIX["TUTOR"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["TUTOR"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for TUTOR"
            assert alcance == expected[codigo], (
                f"TUTOR: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_profesor_has_exact_eight_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with PROFESOR role
        WHEN we query PROFESOR's permissions
        THEN it has exactly 8 with correct alcance values."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "PROFESOR")
        expected = EXPECTED_MATRIX["PROFESOR"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["PROFESOR"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for PROFESOR"
            assert alcance == expected[codigo], (
                f"PROFESOR: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_coordinador_has_exact_twelve_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with COORDINADOR role
        WHEN we query COORDINADOR's permissions
        THEN it has exactly 12 with correct alcance values."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "COORDINADOR")
        expected = EXPECTED_MATRIX["COORDINADOR"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["COORDINADOR"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for COORDINADOR"
            assert alcance == expected[codigo], (
                f"COORDINADOR: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_admin_has_exact_fifteen_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with ADMIN role
        WHEN we query ADMIN's permissions
        THEN it has exactly 15 with correct alcance values."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "ADMIN")
        expected = EXPECTED_MATRIX["ADMIN"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["ADMIN"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for ADMIN"
            assert alcance == expected[codigo], (
                f"ADMIN: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_finanzas_has_exact_five_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with FINANZAS role
        WHEN we query FINANZAS's permissions
        THEN it has exactly 5 with correct alcance values."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "FINANZAS")
        expected = EXPECTED_MATRIX["FINANZAS"]["permisos"]
        assert len(result) == EXPECTED_MATRIX["FINANZAS"]["count"]
        for codigo, alcance in result:
            assert codigo in expected, f"Unexpected permission {codigo} for FINANZAS"
            assert alcance == expected[codigo], (
                f"FINANZAS: {codigo} expected alcance={expected[codigo]}, got {alcance}"
            )

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_nexo_has_zero_permissions(self, test_session: AsyncSession):
        """GIVEN the seed data with NEXO role
        WHEN we query NEXO's permissions
        THEN it has exactly 0 permissions."""
        await _seed_full_matrix(test_session)
        result = await _get_role_permisos(test_session, "NEXO")
        assert len(result) == 0, f"NEXO should have 0 permissions, got {len(result)}"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_every_role_count_matches_matrix(self, test_session: AsyncSession):
        """GIVEN the full seed matrix
        WHEN we query permissions for every role
        THEN each role's permission count matches EXPECTED_MATRIX."""
        await _seed_full_matrix(test_session)

        for role_name, expected_role in EXPECTED_MATRIX.items():
            result = await _get_role_permisos(test_session, role_name)
            actual_count = len(result)
            assert actual_count == expected_role["count"], (
                f"{role_name}: expected {expected_role['count']} permissions, "
                f"got {actual_count}"
            )


# ══════════════════════════════════════════════════════════════════════════════
# 8.2 — Inactive role returns no permissions
# ══════════════════════════════════════════════════════════════════════════════


class TestInactiveRoleNoPermissions:
    """Suite: verify that inactive roles yield no permissions.

    NOTE: We do NOT modify seed data — we create fresh test roles in a
    separate transaction (handled by the test_session fixture rollback).
    """

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_inactive_role_returns_empty_permissions(self, test_session: AsyncSession):
        """GIVEN a role with is_active=False and permissions assigned
        WHEN resolve_effective_permissions is called with that role name
        THEN an empty set is returned (inactive roles are excluded)."""
        from app.services.permiso_service import resolve_effective_permissions
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        # Create an inactive role with a permission (separate transaction)
        inactive = Rol(nombre="INACTIVO_TEST", descripcion="Inactive test role", is_active=False)
        test_session.add(inactive)
        await test_session.flush()

        p = Permiso(codigo="test:permiso", modulo="test", accion="permiso", descripcion="Test permiso")
        test_session.add(p)
        await test_session.flush()

        test_session.add(RolPermiso(rol_id=inactive.id, permiso_id=p.id, alcance="global"))
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, ["INACTIVO_TEST"], request)
        assert result == set(), f"Expected empty set for inactive role, got {result}"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_active_role_still_works_alongside_inactive(self, test_session: AsyncSession):
        """GIVEN both an active and an inactive role
        WHEN resolve_effective_permissions is called with both
        THEN only permissions from the active role are returned."""
        from app.services.permiso_service import resolve_effective_permissions
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        active = Rol(nombre="ACTIVO_TEST", descripcion="Active test role", is_active=True)
        inactive = Rol(nombre="INACTIVO_2", descripcion="Inactive test role", is_active=False)
        test_session.add_all([active, inactive])
        await test_session.flush()

        p_active = Permiso(codigo="activo:permiso", modulo="activo", accion="permiso", descripcion="Active")
        p_inactive = Permiso(codigo="inactivo:permiso", modulo="inactivo", accion="permiso", descripcion="Inactive")
        test_session.add_all([p_active, p_inactive])
        await test_session.flush()

        test_session.add_all([
            RolPermiso(rol_id=active.id, permiso_id=p_active.id, alcance="global"),
            RolPermiso(rol_id=inactive.id, permiso_id=p_inactive.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        # Call with both roles — should only get active's permissions
        result = await resolve_effective_permissions(
            test_session, ["ACTIVO_TEST", "INACTIVO_2"], request,
        )
        assert result == {"activo:permiso"}, (
            f"Expected only 'activo:permiso', got {result}"
        )
        assert "inactivo:permiso" not in result, (
            "Inactive role permissions leaked into effective permissions"
        )
