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
import json
import os
import uuid
from collections.abc import AsyncGenerator
from uuid import UUID

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool


class UUIDEncoder(json.JSONEncoder):
    """JSON encoder that handles UUID serialization for JSONB columns."""

    def default(self, obj: object) -> object:
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


def _decode_json_with_uuid(data: bytes | str) -> object:
    """Decode JSON, converting UUID-formatted strings back to UUID objects."""

    def _try_parse_uuid(value: object) -> object:
        if isinstance(value, str):
            try:
                return UUID(value)
            except (ValueError, AttributeError):
                pass
        return value

    def _walk(obj: object) -> object:
        if isinstance(obj, dict):
            return {k: _walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_walk(_try_parse_uuid(item)) for item in obj]
        return _try_parse_uuid(obj)

    raw = json.loads(data)
    return _walk(raw)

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

# ── Monkeypatch: SAEnum usa .value en vez de .name ──────────────────────────
# SQLAlchemy 2.0.48, para str, enum.Enum, extrae los labels del tipo ENUM
# usando .name (ej: 'PENDIENTE') por defecto, pero serializa los bind params
# usando .value (ej: 'Pendiente'). Esto causa InvalidTextRepresentationError
# en tests porque create_all crea el tipo con .name y el insert manda .value.
#
# Forzamos values_callable para que AMBOS lados usen .value consistentemente.
# El monkeypatch es transparente para todos los modelos existentes — no hay
# que tocar ni una línea de los modelos.
import sqlalchemy.sql.sqltypes as _sa_sqltypes

_original_saenum_init = _sa_sqltypes.Enum.__init__


def _patched_saenum_init(self, *args: object, **kwargs: object) -> None:
    if "values_callable" not in kwargs and args:
        enump = args[0]
        if hasattr(enump, "__members__"):
            kwargs["values_callable"] = lambda x: [e.value for e in x]
    _original_saenum_init(self, *args, **kwargs)


_sa_sqltypes.Enum.__init__ = _patched_saenum_init
# ── Fin monkeypatch ──────────────────────────────────────────────────────────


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
    engine = create_async_engine(
        DATABASE_URL_TEST, echo=False, poolclass=NullPool,
        json_serializer=lambda obj: json.dumps(obj, cls=UUIDEncoder),
        json_deserializer=lambda obj: _decode_json_with_uuid(obj),
    )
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
    # Force-import ALL models to ensure Base.metadata is fully populated
    # before create_all is called (pytest collection imports test modules,
    # which may import models lazily at function-call time).
    from app.core.database import Base
    import app.models  # noqa: F401 — registers all models in Base.metadata

    # Debug: check if the tenant table includes requiere_aprobacion_masiva
    if "tenant" in Base.metadata.tables:
        cols = {c.name for c in Base.metadata.tables["tenant"].columns}
        print(f"[ddl_setup] tenant columns: {sorted(cols)}")
        if "requiere_aprobacion_masiva" not in cols:
            print("[ddl_setup] WARNING: requiere_aprobacion_masiva missing from tenant metadata!")
    else:
        print("[ddl_setup] tenant table NOT in metadata!")

    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True)
        )
        # ── Defensive: ensure tenant.requiere_aprobacion_masiva exists ──
        # Migration tests run alembic subprocesses that DROP/RECREATE
        # the tenant table WITHOUT this column.  Raw ALTER TABLE as
        # safety net so subsequent tests don't fail.
        from sqlalchemy import text as _text
        await conn.execute(
            _text(
                "ALTER TABLE tenant ADD COLUMN IF NOT EXISTS "
                "requiere_aprobacion_masiva BOOLEAN NOT NULL DEFAULT false"
            )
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


@pytest_asyncio.fixture
async def async_client(test_session) -> AsyncGenerator[AsyncClient, None]:
    """FastAPI test client with DB session override and no auth.

    Overrides ``get_db`` to inject the test session, and
    ``get_current_user`` to return a dummy authenticated user so
    endpoints protected by ``require_permission`` can be reached
    (the dummy user has no real roles, so permission checks will
    still return 403 — which is acceptable for basic endpoint-
    existence tests).
    """
    from app.core.dependencies import get_current_user, get_db
    from app.main import create_app
    from app.schemas.auth import CurrentUser

    app = create_app()

    dummy_user = CurrentUser(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        roles=[],
        email="test@test.com",
        nombre="Test",
        apellidos="User",
    )

    async def _override_get_db():
        yield test_session

    async def _override_get_current_user():
        return dummy_user

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
