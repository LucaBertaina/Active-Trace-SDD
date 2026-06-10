"""Tests for Alembic migrations — programmatic round-trip verification.

Runs Alembic CLI as a subprocess (``python -m alembic <cmd>``) so that
the migration commands execute in their own process and don't conflict
with the async event loop used by pytest-asyncio.

This test only touches the ``tenant`` and ``alembic_version`` tables.
It does NOT drop other tables that ``ddl_setup`` may have created.
"""

import os
import subprocess
import sys

import pytest

ALEMBIC_DIR = os.path.join(os.path.dirname(__file__), "..")
TEST_DB_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test"


def _run_alembic(*args: str) -> str:
    """Run ``alembic <args>`` via subprocess and return stdout+stderr."""
    env = {**os.environ, "DATABASE_URL": TEST_DB_URL}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        capture_output=True,
        text=True,
        cwd=ALEMBIC_DIR,
        env=env,
    )
    if result.returncode != 0:
        msg = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"alembic {' '.join(args)} failed:\n{msg}")
    return result.stdout + result.stderr


def _table_exists(table: str) -> bool:
    """Check if *table* exists in the test database."""
    import asyncpg  # type: ignore[import-untyped]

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

    import asyncio

    return asyncio.run(_check())


@pytest.mark.requires_db
def test_migration_001_applies_and_rolls_back():
    """GIVEN the test database
    WHEN migration 001 is applied (upgrade head)
    THEN the tenant table exists
    WHEN migration 001 is rolled back (downgrade -1)
    THEN the tenant table is dropped
    WHEN migration 001 is re-applied (upgrade head)
    THEN the tenant table is re-created.

    Cleanup: leaves the tenant table in place so other tests
    (which rely on ``ddl_setup`` with ``checkfirst=True``) continue to work.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    # ── Drop everything to start fresh ────────────────────────
    async def _reset_all():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_reset_all())

    # ── UPGRADE to head (001+002+003+004+005) ────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("tenant"), "tenant table should exist after upgrade"

    # ── DOWNGRADE to 001 (revert 003, then 002) ──────────────────
    _run_alembic("downgrade", "b84649168dd6")
    assert _table_exists("tenant"), \
        "tenant table should survive downgrade (created in migration 001)"
    assert not _table_exists("user"), \
        "user table should be dropped after downgrade to 001"
    assert not _table_exists("refresh_token"), \
        "refresh_token table should be dropped after downgrade to 001"
    assert not _table_exists("rol"), \
        "rol table should be dropped after downgrade to 001"

    # ── RE-UPGRADE to head (001+002+003) ─────────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("tenant"), \
        "tenant table should exist after re-applying upgrade"
    assert _table_exists("user"), \
        "user table should exist after re-applying upgrade"
    assert _table_exists("refresh_token"), \
        "refresh_token table should exist after re-applying upgrade"
    assert _table_exists("rol"), \
        "rol table should exist after re-applying upgrade"

    # tenant table left in place for other tests


@pytest.mark.requires_db
def test_migration_004_applies_and_rolls_back():
    """GIVEN migrations 001-003 applied
    WHEN migration 004 is applied (upgrade head)
    THEN carrera, cohorte, materia tables and estado_entidad type exist
    WHEN migration 004 is rolled back (downgrade -1)
    THEN those tables are dropped
    WHEN migration 004 is re-applied (upgrade head)
    THEN tables are re-created.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    async def _reset_to_003():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    async def _table_exists(table: str) -> bool:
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

    async def _type_exists(type_name: str) -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM pg_type "
                "  WHERE typname = $1 AND typtype = 'e'"
                ")",
                type_name,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    asyncio.run(_reset_to_003())

    # ── Apply migrations 001-003 first ──────────────────────────
    _run_alembic("upgrade", "2e0bd65bc346")
    assert asyncio.run(_table_exists("tenant")), "tenant table should exist"
    assert asyncio.run(_table_exists("user")), "user table should exist"
    assert asyncio.run(_table_exists("rol")), "rol table should exist"

    # ── Apply migration 004 ─────────────────────────────────────
    _run_alembic("upgrade", "head")
    assert asyncio.run(_table_exists("carrera")), "carrera table should exist after migration 004"
    assert asyncio.run(_table_exists("cohorte")), "cohorte table should exist after migration 004"
    assert asyncio.run(_table_exists("materia")), "materia table should exist after migration 004"
    assert asyncio.run(_type_exists("estado_entidad")), "estado_entidad type should exist"

    # ── Downgrade to 003 (revert 005+004) ───────────────────────────
    _run_alembic("downgrade", "2e0bd65bc346")
    assert not asyncio.run(_table_exists("carrera")), "carrera table should be dropped after downgrade"
    assert not asyncio.run(_table_exists("cohorte")), "cohorte table should be dropped after downgrade"
    assert not asyncio.run(_table_exists("materia")), "materia table should be dropped after downgrade"
    assert not asyncio.run(_type_exists("estado_entidad")), "estado_entidad type should be dropped"

    # ── Re-apply migration 004+005 ──────────────────────────────────
    _run_alembic("upgrade", "head")
    assert asyncio.run(_table_exists("carrera")), "carrera table should exist after re-apply"
    assert asyncio.run(_table_exists("cohorte")), "cohorte table should exist after re-apply"
    assert asyncio.run(_table_exists("materia")), "materia table should exist after re-apply"
    assert asyncio.run(_type_exists("estado_entidad")), "estado_entidad type should exist after re-apply"


@pytest.mark.requires_db
def test_migration_002_applies_and_rolls_back():
    """GIVEN migration 001 applied (tenant table exists)
    WHEN migration 002 is applied (upgrade head)
    THEN user, refresh_token, recovery_token tables exist
    WHEN migration 002 is rolled back (downgrade -1)
    THEN those tables are dropped BUT tenant remains
    WHEN migration 002 is re-applied (upgrade head)
    THEN those tables are re-created.

    Cleanup: leaves all tables in place for ddl_setup compatibility.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    # ── Drop everything to start fresh ────────────────────────
    async def _reset_all():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_reset_all())

    # ── Apply migration 001 first ─────────────────────────────
    _run_alembic("upgrade", "b84649168dd6")
    assert _table_exists("tenant"), "tenant table should exist after migration 001"

    # ── Apply migrations 002+003+004 ──────────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("user"), "user table should exist after migration 002"
    assert _table_exists("refresh_token"), \
        "refresh_token table should exist after migration 002"
    assert _table_exists("recovery_token"), \
        "recovery_token table should exist after migration 002"
    assert _table_exists("rol"), \
        "rol table should exist after migration 003"
    assert _table_exists("tenant"), "tenant table should still exist"

    # ── Downgrade to 001 (revert 003, then 002) ───────────────
    _run_alembic("downgrade", "b84649168dd6")
    assert not _table_exists("user"), \
        "user table should be dropped after downgrade to 001"
    assert not _table_exists("refresh_token"), \
        "refresh_token table should be dropped after downgrade to 001"
    assert not _table_exists("recovery_token"), \
        "recovery_token table should be dropped after downgrade to 001"
    assert not _table_exists("rol"), \
        "rol table should be dropped after downgrade to 001"
    assert _table_exists("tenant"), "tenant table should survive downgrade to 001"

    # ── Re-apply migrations 002+003 ───────────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("user"), "user table should exist after re-apply"
    assert _table_exists("refresh_token"), \
        "refresh_token table should exist after re-apply"
    assert _table_exists("recovery_token"), \
        "recovery_token table should exist after re-apply"
    assert _table_exists("rol"), \
        "rol table should exist after re-apply"


@pytest.mark.requires_db
def test_migration_003_applies_and_rolls_back():
    """GIVEN migrations 001+002 applied (tenant+user tables exist)
    WHEN migration 003 is applied (upgrade head)
    THEN rol, permiso, rol_permiso tables exist
    WHEN migration 003 is rolled back (downgrade -1)
    THEN those tables are dropped BUT tenant/user remain
    WHEN migration 003 is re-applied (upgrade head)
    THEN those tables are re-created with seed data.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    async def _reset_all():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    asyncio.run(_reset_all())

    # Ensure we're at migration 002
    _run_alembic("upgrade", "1d0db959535a")
    assert _table_exists("tenant"), "tenant table should exist after migration 002"
    assert _table_exists("user"), "user table should exist after migration 002"

    # ── Apply migrations 003+004 ──────────────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("rol"), "rol table should exist after migration 003"
    assert _table_exists("permiso"), "permiso table should exist after migration 003"
    assert _table_exists("rol_permiso"), \
        "rol_permiso table should exist after migration 003"
    assert _table_exists("tenant"), "tenant table should still exist"
    assert _table_exists("user"), "user table should still exist"

    # ── Verify seed data ───────────────────────────────────────
    async def _check_seed():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            rol_count = await conn.fetchval("SELECT COUNT(*) FROM rol")
            assert rol_count == 7, f"Expected 7 roles, got {rol_count}"

            permiso_count = await conn.fetchval("SELECT COUNT(*) FROM permiso")
            assert permiso_count == 22, f"Expected 22 permissions, got {permiso_count}"

            rp_count = await conn.fetchval("SELECT COUNT(*) FROM rol_permiso")
            assert rp_count > 0, "Expected non-zero rol_permiso entries"

            # Check NEXO has 0 permissions
            nexo_count = await conn.fetchval(
                "SELECT COUNT(*) FROM rol_permiso rp "
                "JOIN rol r ON r.id = rp.rol_id "
                "WHERE r.nombre = 'NEXO'"
            )
            assert nexo_count == 0, f"NEXO should have 0 permissions, got {nexo_count}"
        finally:
            await conn.close()

    asyncio.run(_check_seed())

    # ── Downgrade to 002 (revert 004, then 003) ────────────────
    _run_alembic("downgrade", "1d0db959535a")
    assert not _table_exists("rol"), \
        "rol table should be dropped after downgrade to 002"
    assert not _table_exists("permiso"), \
        "permiso table should be dropped after downgrade to 002"
    assert not _table_exists("rol_permiso"), \
        "rol_permiso table should be dropped after downgrade to 002"
    assert _table_exists("tenant"), "tenant table should survive downgrade to 002"
    assert _table_exists("user"), "user table should survive downgrade to 002"

    # ── Re-apply migrations 003+004 ───────────────────────────
    _run_alembic("upgrade", "head")
    assert _table_exists("rol"), "rol table should exist after re-apply"
    assert _table_exists("permiso"), "permiso table should exist after re-apply"
    assert _table_exists("rol_permiso"), \
        "rol_permiso table should exist after re-apply"

    # Verify seed data again
    asyncio.run(_check_seed())

    # ── Cleanup: truncate seed tables so model tests start clean ──
    async def _truncate_seed():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('TRUNCATE TABLE rol_permiso, permiso, rol CASCADE')
        finally:
            await conn.close()

    asyncio.run(_truncate_seed())


@pytest.mark.requires_db
def test_migration_005_applies_and_rolls_back():
    """GIVEN migrations 001-003 applied (no PII columns yet)
    WHEN migration 005 is applied (upgrade head)
    THEN asignacion table, estado_usuario type, and PII columns exist
    WHEN migration 005 is rolled back (downgrade to 003)
    THEN those are removed
    WHEN migration 005 is re-applied (upgrade head)
    THEN they are re-created.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    async def _reset_all():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
        finally:
            await conn.close()

    async def _table_exists(table: str) -> bool:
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

    async def _type_exists(type_name: str) -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM pg_type "
                "  WHERE typname = $1 AND typtype = 'e'"
                ")",
                type_name,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _column_exists(table: str, column: str) -> bool:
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
                "    AND table_name = $1 AND column_name = $2"
                ")",
                table, column,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _column_default(table: str, column: str) -> str | None:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT column_default FROM information_schema.columns "
                "WHERE table_schema = 'public' "
                "  AND table_name = $1 AND column_name = $2",
                table, column,
            )
            return row[0] if row else None
        finally:
            await conn.close()

    PII_COLUMNS = ["dni", "cuil", "cbu", "alias_cbu", "banco",
                   "regional", "legajo", "legajo_profesional",
                   "facturador", "estado"]

    asyncio.run(_reset_all())

    # ── Apply migrations 001-003 first ──────────────────────────
    _run_alembic("upgrade", "2e0bd65bc346")
    assert asyncio.run(_table_exists("tenant")), "tenant table should exist"
    assert asyncio.run(_table_exists("user")), "user table should exist"
    assert asyncio.run(_table_exists("rol")), "rol table should exist"

    # Verify NO PII columns exist yet
    for col in PII_COLUMNS:
        exists = asyncio.run(_column_exists("user", col))
        assert not exists, f"PII column '{col}' should NOT exist before migration 005"

    # ── Apply migrations 004+005 ────────────────────────────────
    _run_alembic("upgrade", "head")
    assert asyncio.run(_table_exists("asignacion")), \
        "asignacion table should exist after migration 005"
    assert asyncio.run(_type_exists("estado_usuario")), \
        "estado_usuario type should exist"
    assert asyncio.run(_type_exists("estado_entidad")), \
        "estado_entidad type should exist (from migration 004)"

    # Verify PII columns exist now
    for col in PII_COLUMNS:
        exists = asyncio.run(_column_exists("user", col))
        assert exists, f"PII column '{col}' should exist after migration 005"

    # Verify estado column has default 'ACTIVO'
    default_val = asyncio.run(_column_default("user", "estado"))
    assert default_val is not None, "estado column should have a default"
    assert "'ACTIVO'" in default_val or default_val == "ACTIVO", \
        f"estado default should be 'ACTIVO', got {default_val!r}"

    # ── Downgrade to 003 (revert 005+004) ───────────────────────────
    _run_alembic("downgrade", "2e0bd65bc346")
    assert not asyncio.run(_table_exists("asignacion")), \
        "asignacion table should be dropped after downgrade"
    assert not asyncio.run(_type_exists("estado_usuario")), \
        "estado_usuario type should be dropped"
    assert not asyncio.run(_type_exists("estado_entidad")), \
        "estado_entidad type should be dropped (reverted with 004)"
    assert not asyncio.run(_table_exists("carrera")), \
        "carrera table should be dropped (reverted with 004)"
    assert not asyncio.run(_table_exists("materia")), \
        "materia table should be dropped (reverted with 004)"

    # Verify PII columns are gone
    for col in PII_COLUMNS:
        exists = asyncio.run(_column_exists("user", col))
        assert not exists, \
            f"PII column '{col}' should be gone after downgrade"

    # ── Re-apply migrations 004+005 ──────────────────────────────────
    _run_alembic("upgrade", "head")
    assert asyncio.run(_table_exists("asignacion")), \
        "asignacion table should exist after re-apply"
    assert asyncio.run(_type_exists("estado_usuario")), \
        "estado_usuario type should exist after re-apply"
    assert asyncio.run(_type_exists("estado_entidad")), \
        "estado_entidad type should exist after re-apply"
    assert asyncio.run(_table_exists("carrera")), \
        "carrera table should exist after re-apply"
    assert asyncio.run(_table_exists("materia")), \
        "materia table should exist after re-apply"

    # Verify PII columns are back
    for col in PII_COLUMNS:
        exists = asyncio.run(_column_exists("user", col))
        assert exists, f"PII column '{col}' should exist after re-apply"

    # ── Cleanup: truncate seed tables so subsequent tests start clean ──
    async def _truncate_seed():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('TRUNCATE TABLE rol_permiso, permiso, rol CASCADE')
        finally:
            await conn.close()

    asyncio.run(_truncate_seed())


@pytest.mark.requires_db
def test_migration_006_applies_and_rolls_back():
    """GIVEN migrations 001-005 applied
    WHEN migration 006 is applied (upgrade head)
    THEN audit_log table exists with columns, FK constraints, and indices
    AND impersonacion:usar + auditoria:consultar permissions exist
    AND UPDATE/DELETE trigger rejects modifications
    WHEN migration 006 is rolled back (downgrade to 005)
    THEN audit_log table and new permissions are removed.
    """
    import asyncio
    import asyncpg  # type: ignore[import-untyped]

    async def _reset_to_005():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DROP TABLE IF EXISTS "audit_log" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "asignacion" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "materia" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "cohorte" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "carrera" CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_entidad CASCADE')
            await conn.execute('DROP TYPE IF EXISTS estado_usuario CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol_permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "permiso" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "rol" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "recovery_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "refresh_token" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "user" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "tenant" CASCADE')
            await conn.execute('DROP TABLE IF EXISTS "alembic_version" CASCADE')
            await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
        finally:
            await conn.close()

    async def _table_exists(table: str) -> bool:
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

    async def _column_exists(table: str, column: str) -> bool:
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
                "    AND table_name = $1 AND column_name = $2"
                ")",
                table, column,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _index_exists(index_name: str) -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM pg_indexes "
                "  WHERE indexname = $1"
                ")",
                index_name,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _permiso_exists(codigo: str) -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM permiso WHERE codigo = $1"
                ")",
                codigo,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _trigger_exists() -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.triggers "
                "  WHERE event_object_table = 'audit_log' "
                "    AND trigger_name = 'trg_audit_log_append_only'"
                ")",
            )
            return row[0] if row else False
        finally:
            await conn.close()

    async def _fk_exists(fk_name: str) -> bool:
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            row = await conn.fetchrow(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.table_constraints "
                "  WHERE constraint_type = 'FOREIGN KEY' "
                "    AND constraint_name = $1"
                ")",
                fk_name,
            )
            return row[0] if row else False
        finally:
            await conn.close()

    asyncio.run(_reset_to_005())

    # ── Apply migrations 001-005 first ──────────────────────────
    _run_alembic("upgrade", "a1b2c3d4e5f6")
    assert asyncio.run(_table_exists("tenant")), "tenant table should exist"
    assert asyncio.run(_table_exists("user")), "user table should exist"

    # ── Apply migration 006 ─────────────────────────────────────
    _run_alembic("upgrade", "head")

    # Verify audit_log table exists
    assert asyncio.run(_table_exists("audit_log")), \
        "audit_log table should exist after migration 006"

    # Verify all columns exist
    AUDIT_COLUMNS = [
        "id", "tenant_id", "fecha_hora", "actor_id", "impersonado_id",
        "materia_id", "accion", "detalle", "filas_afectadas", "ip", "user_agent",
    ]
    for col in AUDIT_COLUMNS:
        exists = asyncio.run(_column_exists("audit_log", col))
        assert exists, f"Column '{col}' should exist in audit_log"

    # Verify FK constraints
    assert asyncio.run(_fk_exists("fk_audit_log_tenant_id")), \
        "FK fk_audit_log_tenant_id should exist"
    assert asyncio.run(_fk_exists("fk_audit_log_actor_id")), \
        "FK fk_audit_log_actor_id should exist"

    # Verify indices
    assert asyncio.run(_index_exists("ix_audit_log_tenant_fecha")), \
        "Index ix_audit_log_tenant_fecha should exist"
    assert asyncio.run(_index_exists("ix_audit_log_tenant_accion")), \
        "Index ix_audit_log_tenant_accion should exist"
    assert asyncio.run(_index_exists("ix_audit_log_tenant_actor")), \
        "Index ix_audit_log_tenant_actor should exist"

    # Verify trigger exists
    assert asyncio.run(_trigger_exists()), \
        "Trigger trg_audit_log_append_only should exist"

    # Verify trigger actually rejects UPDATE
    async def _verify_trigger_rejects():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            # Insert a tenant and user for FK compliance
            import uuid as _uuid
            tenant_id = _uuid.uuid4()
            await conn.execute(
                "INSERT INTO tenant (id, name, slug) VALUES ($1, 'Test', 'test-006')",
                tenant_id,
            )
            actor_id = _uuid.uuid4()
            await conn.execute(
                "INSERT INTO \"user\" (id, tenant_id, email, email_hash, "
                "password_hash, nombre, apellidos) "
                "VALUES ($1, $2, 'actor@test.com', 'hash', 'hash', 'Actor', 'Test')",
                actor_id, tenant_id,
            )
            row_id = await conn.fetchval(
                "INSERT INTO audit_log (id, tenant_id, actor_id, accion, ip) "
                "VALUES (gen_random_uuid(), $1, $2, 'TEST', 'SYSTEM') "
                "RETURNING id",
                tenant_id, actor_id,
            )
            assert row_id is not None, "Insert should succeed"

            # UPDATE should fail
            try:
                await conn.execute(
                    "UPDATE audit_log SET accion = 'CHANGED' WHERE id = $1",
                    row_id,
                )
                assert False, "UPDATE should have raised an exception"
            except asyncpg.exceptions.RaiseError:
                pass  # Expected

            # DELETE should fail
            try:
                await conn.execute("DELETE FROM audit_log WHERE id = $1", row_id)
                assert False, "DELETE should have raised an exception"
            except asyncpg.exceptions.RaiseError:
                pass  # Expected

        finally:
            await conn.close()

    asyncio.run(_verify_trigger_rejects())

    # Verify new permissions exist
    assert asyncio.run(_permiso_exists("impersonacion:usar")), \
        "impersonacion:usar permission should exist"
    assert asyncio.run(_permiso_exists("auditoria:consultar")), \
        "auditoria:consultar permission should exist"

    # ── Downgrade to 005 (revert 006) ────────────────────────────────
    _run_alembic("downgrade", "a1b2c3d4e5f6")
    assert not asyncio.run(_table_exists("audit_log")), \
        "audit_log table should be dropped after downgrade"
    assert not asyncio.run(_permiso_exists("impersonacion:usar")), \
        "impersonacion:usar should be removed after downgrade"
    assert not asyncio.run(_permiso_exists("auditoria:consultar")), \
        "auditoria:consultar should be removed after downgrade"
    assert not asyncio.run(_trigger_exists()), \
        "Trigger should be removed after downgrade"

    # ── Re-apply migration 006 ──────────────────────────────────────
    _run_alembic("upgrade", "head")
    assert asyncio.run(_table_exists("audit_log")), \
        "audit_log table should exist after re-apply"
    assert asyncio.run(_permiso_exists("impersonacion:usar")), \
        "impersonacion:usar should exist after re-apply"
    assert asyncio.run(_permiso_exists("auditoria:consultar")), \
        "auditoria:consultar should exist after re-apply"

    # ── Cleanup: truncate seed tables so subsequent tests start clean ──
    async def _truncate_seed():
        conn = await asyncpg.connect(
            user="postgres", password="postgres",
            host="localhost", port=5432,
            database="activia_trace_test",
        )
        try:
            await conn.execute('DELETE FROM audit_log')
            await conn.execute("DELETE FROM \"user\" WHERE email = 'actor@test.com'")
            await conn.execute("DELETE FROM tenant WHERE slug = 'test-006'")
            await conn.execute('TRUNCATE TABLE rol_permiso, permiso, rol CASCADE')
        finally:
            await conn.close()

    asyncio.run(_truncate_seed())
