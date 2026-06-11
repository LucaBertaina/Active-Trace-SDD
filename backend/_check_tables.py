"""Check what tables exist before and after _reset_all."""
import asyncio
import asyncpg

async def show_tables(label):
    conn = await asyncpg.connect(
        user="postgres", password="postgres",
        host="localhost", port=5432,
        database="activia_trace_test",
    )
    rows = await conn.fetch(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema='public' ORDER BY table_name"
    )
    names = [r["table_name"] for r in rows]
    print(f"[{label}] {len(names)} tables: {', '.join(names)}")
    await conn.close()

async def reset_all():
    conn = await asyncpg.connect(
        user="postgres", password="postgres",
        host="localhost", port=5432,
        database="activia_trace_test",
    )
    try:
        for tbl in ["audit_log", "asignacion", "materia", "cohorte", "carrera",
                     "rol_permiso", "permiso", "rol", "recovery_token",
                     "refresh_token", "user", "tenant", "alembic_version"]:
            await conn.execute(f'DROP TABLE IF EXISTS "{tbl}" CASCADE')
        for typ in ["estado_entidad", "estado_usuario"]:
            await conn.execute(f'DROP TYPE IF EXISTS {typ} CASCADE')
        await conn.execute('DROP FUNCTION IF EXISTS audit_log_append_only CASCADE')
    finally:
        await conn.close()

async def main():
    await show_tables("before reset")
    await reset_all()
    await show_tables("after reset")

asyncio.run(main())
