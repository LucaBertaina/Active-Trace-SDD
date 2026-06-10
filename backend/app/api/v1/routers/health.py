"""Health-check endpoint para activia-trace.

Expone ``GET /health`` que reporta:
- ``status``: liveness de la aplicación (siempre ``"ok"``).
- ``database``: readiness de la base de datos (``"up"`` o ``"down"``).
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    """Verifica el estado de la aplicación y la conexión a la base de datos.

    Ejecuta un ``SELECT 1`` contra la DB para determinar readiness.
    Si la consulta falla, el endpoint NO se cae — reporta
    ``database: "down"`` y continúa.

    Returns:
        dict con ``status`` (siempre ``"ok"``) y ``database``
        (``"up"`` o ``"down"``).
    """
    db_status = "up"
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
    except Exception as exc:
        logger.warning("Health check — DB no disponible: %s", exc)
        db_status = "down"

    return {"status": "ok", "database": db_status}
