"""Configuración del engine async de SQLAlchemy 2.0 y la factory de sesiones.

Provee:

- ``engine`` — instancia única de ``AsyncEngine`` (asyncpg).
- ``AsyncSessionLocal`` — factory de sesiones async (``async_sessionmaker``)
  con ``expire_on_commit=False``.
- ``Base`` — clase declarativa base para todos los modelos ORM.
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Clase base declarativa para todos los modelos ORM del dominio."""
