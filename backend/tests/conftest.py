"""Fixtures compartidos para la suite de tests del backend.

Provee:

- ``test_engine`` — engine async apuntando a la base de datos de test.
- ``test_session`` — sesión async aislada para cada test.
- ``ddl_setup`` — crea todas las tablas una vez por módulo y las dropea al final.

Antes de cualquier import de la aplicación, establece las variables de
entorno requeridas para que ``Settings`` se instancie correctamente con
los valores de test.
"""

import asyncio
import os
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

# --- Configuración de entorno para tests ---
# Se ejecuta ANTES de cualquier import de app.* para que el singleton
# de Settings se construya con valores válidos de test.
DATABASE_URL_TEST = os.getenv(
    "DATABASE_URL_TEST",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace_test",
)

os.environ.setdefault("DATABASE_URL", DATABASE_URL_TEST)
os.environ.setdefault("SECRET_KEY", "a" * 32)
os.environ.setdefault("ENCRYPTION_KEY", "b" * 32)
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
# ---


@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the entire test session.

    Workaround for Windows ProactorEventLoop — without this, the loop
    is closed between test functions, breaking async fixtures that span
    multiple tests (e.g. the session-scoped test_engine).
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Engine async de alcance session para la base de datos de test.

    Uses ``NullPool`` so each session gets its own connection, avoiding
    ``asyncpg`` "another operation is in progress" errors on Windows.
    """
    engine = create_async_engine(DATABASE_URL_TEST, echo=False, poolclass=NullPool)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def ddl_setup(test_engine):
    """Create all tables once per session, drop after all tests complete.

    Uses ``run_sync`` with ``checkfirst=False`` to avoid the ``has_table``
    reflection that conflicts with asyncpg on Windows.
    """
    from app.core.database import Base

    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True)
        )
        await conn.commit()
    yield
    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.drop_all(sync_conn, checkfirst=True)
        )
        await conn.commit()


@pytest_asyncio.fixture
async def test_session(test_engine, ddl_setup) -> AsyncGenerator[AsyncSession, None]:
    """Sesión async aislada para cada test, con rollback forzado al final.

    Cada test recibe una sesión dentro de una transacción que se revierte
    al finalizar (rollback explícito en ``finally``), dejando la base de
    datos limpia entre tests.
    """
    session = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )()
    try:
        await session.begin()
        yield session
    finally:
        await session.rollback()
        await session.close()
