"""Entrypoint mínimo del worker de background.

Placeholder para el worker de cola de comunicaciones. La tecnología
de la cola (asyncio propio / Celery / ARQ) se define en ADR-003.

Este script se ejecuta como comando del contenedor ``worker`` en
docker-compose. Mientras no haya una cola real, loguea un heartbeat
periódico para confirmar que el entrypoint arranca correctamente.
"""

import asyncio
import logging

from app.core.logging import setup_logging

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_SECONDS = 60


async def main() -> None:
    """Bucle principal del worker.

    En C-01 es un loop no-op que emite un heartbeat cada
    ``HEARTBEAT_INTERVAL_SECONDS`` segundos. Cuando ADR-003 se
    resuelva, este entrypoint arrancará el engine de la cola
    de comunicaciones.
    """
    setup_logging()
    logger.info("Worker iniciado (placeholder — heartbeat cada %ss)", HEARTBEAT_INTERVAL_SECONDS)

    try:
        while True:
            logger.debug("Worker heartbeat — sin tareas pendientes")
            await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        logger.info("Worker detenido por señal de cancelación")
    except KeyboardInterrupt:
        logger.info("Worker detenido por interrupción de teclado")


if __name__ == "__main__":
    asyncio.run(main())
