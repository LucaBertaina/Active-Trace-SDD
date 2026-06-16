"""Configuración del engine async de SQLAlchemy 2.0 y la factory de sesiones.

Provee:

- ``engine`` — instancia única de ``AsyncEngine`` (asyncpg).
- ``AsyncSessionLocal`` — factory de sesiones async (``async_sessionmaker``)
  con ``expire_on_commit=False``.
- ``Base`` — clase declarativa base para todos los modelos ORM.
"""

import json
from uuid import UUID

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class UUIDEncoder(json.JSONEncoder):
    """JSON encoder that handles UUID serialization for JSONB columns."""

    def default(self, obj: object) -> object:
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


settings = get_settings()

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    json_serializer=lambda obj: json.dumps(obj, cls=UUIDEncoder),
    json_deserializer=lambda obj: _decode_json_with_uuid(obj),
)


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

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Clase base declarativa para todos los modelos ORM del dominio."""
