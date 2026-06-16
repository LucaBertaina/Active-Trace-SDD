"""Alembic environment configuration — async engine.

Configurado para usar el engine async de SQLAlchemy 2.0 + asyncpg.
Las migraciones de dominio (001 en adelante) se escribirán en C-02.
"""

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

# ── Bootstrap: asegurar vars de entorno mínimas ──────────────────
# Evita que Settings() falle si no hay .env presente (ej: en CI).
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/activia_trace")
os.environ.setdefault("SECRET_KEY", "a" * 32)
os.environ.setdefault("ENCRYPTION_KEY", "b" * 32)
# ────────────────────────────────────────────────────────────────

# Alembic Config object
config = context.config

# Logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ── Target metadata ─────────────────────────────────────────────
# Apunta a la Base declarativa del proyecto para autogenerate.
from app.core.database import Base  # noqa: E402

# Importar modelos para que se registren en Base.metadata
import app.models.asignacion  # noqa: E402, F401
import app.models.aviso  # noqa: E402, F401
import app.models.calificacion  # noqa: E402, F401
import app.models.carrera  # noqa: E402, F401
import app.models.cohorte  # noqa: E402, F401
import app.models.comunicacion  # noqa: E402, F401
import app.models.factura  # noqa: E402, F401
import app.models.hilo_mensaje  # noqa: E402, F401
import app.models.liquidacion  # noqa: E402, F401
import app.models.mensaje  # noqa: E402, F401
import app.models.materia  # noqa: E402, F401
import app.models.mixins  # noqa: E402, F401
import app.models.padron  # noqa: E402, F401
import app.models.permiso  # noqa: E402, F401
import app.models.programa_materia  # noqa: E402, F401
import app.models.recovery_token  # noqa: E402, F401
import app.models.refresh_token  # noqa: E402, F401
import app.models.rol  # noqa: E402, F401
import app.models.rol_permiso  # noqa: E402, F401
import app.models.salario_base  # noqa: E402, F401
import app.models.salario_plus  # noqa: E402, F401
import app.models.tenant  # noqa: E402, F401
import app.models.umbral_materia  # noqa: E402, F401
import app.models.user  # noqa: E402, F401

target_metadata = Base.metadata

# ── Database URL ─────────────────────────────────────────────────
# Usa la misma URL que la aplicación (desde Settings).
# Si no está configurada en alembic.ini, se lee de DATABASE_URL.
DATABASE_URL = config.get_main_option("sqlalchemy.url")
if DATABASE_URL == "driver://user:pass@localhost/dbname":
    # Valor por defecto de alembic init — usar el de Settings
    from app.core.config import get_settings  # noqa: E402

    DATABASE_URL = get_settings().DATABASE_URL


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    Genera SQL sin conectar a la base de datos.
    """
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """Ejecuta las migraciones sobre una conexión activa."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)

    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await engine.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (sync wrapper)."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
