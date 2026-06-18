"""Check what values SQLAlchemy creates for enums."""
import os
os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test"
os.environ["SECRET_KEY"] = "a" * 32
os.environ["ENCRYPTION_KEY"] = "b" * 32
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"

import asyncio
import json
import uuid

async def main():
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from sqlalchemy.pool import NullPool
    from app.core.database import Base
    import app.models  # noqa: F401
    from app.models import Tarea, Tenant
    from app.models.enums import EstadoTarea

    engine = create_async_engine(
        "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test",
        echo=False, poolclass=NullPool,
    )

    async with engine.connect() as conn:
        await conn.run_sync(lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True))
        await conn.commit()
        print("Tables created.")

    await engine.dispose()

    # Now check the enums
    import asyncpg
    conn = await asyncpg.connect(
        user='postgres', password='postgres',
        host='localhost', port=5432,
        database='activia_trace_test'
    )
    enums = await conn.fetch(
        "SELECT typname, enumlabel FROM pg_enum e "
        "JOIN pg_type t ON e.enumtypid = t.oid "
        "ORDER BY typname, enumlabel"
    )
    print(f"\nEnums created ({len(enums)} labels):")
    current_type = None
    for e in enums:
        if e['typname'] != current_type:
            current_type = e['typname']
            print(f"\n  {current_type}:")
        print(f"    - '{e['enumlabel']}'")

    await conn.close()

    # Now try inserting
    engine2 = create_async_engine(
        "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test",
        echo=True, poolclass=NullPool,
    )
    Session = async_sessionmaker(bind=engine2, class_=AsyncSession, expire_on_commit=False)

    session = Session()
    await session.begin()
    try:
        tenant = Tenant(name="Test", slug="test-enum-2")
        session.add(tenant)
        await session.flush()
        print(f"\nTenant created: {tenant.id}")

        tarea = Tarea(
            tenant_id=tenant.id,
            asignado_a=uuid.uuid4(),
            asignado_por=uuid.uuid4(),
            estado=EstadoTarea.PENDIENTE,
            descripcion="Test tarea",
        )
        print(f"\nEstadoTarea.PENDIENTE = {EstadoTarea.PENDIENTE!r}")
        print(f"str(EstadoTarea.PENDIENTE) = {str(EstadoTarea.PENDIENTE)!r}")
        print(f"EstadoTarea.PENDIENTE.name = {EstadoTarea.PENDIENTE.name!r}")
        print(f"EstadoTarea.PENDIENTE.value = {EstadoTarea.PENDIENTE.value!r}")

        session.add(tarea)
        await session.flush()
        print(f"INSERT OK: tarea {tarea.id} with estado={tarea.estado!r}")
        await session.commit()
    except Exception as e:
        await session.rollback()
        print(f"\nINSERT ERROR: {type(e).__name__}: {e}")
    finally:
        await session.close()
        await engine2.dispose()

    # Cleanup: drop all tables
    async with engine2.connect() as conn:
        await conn.run_sync(lambda sync_conn: Base.metadata.drop_all(sync_conn, checkfirst=True))
        await conn.commit()

asyncio.run(main())
