"""Entrypoint del worker de background.

Ejecuta tres tareas concurrentes:
1. Heartbeat periódico (señal de vida del worker).
2. Sync periódico de padrones desde Moodle (cada 6h por defecto).
3. Dispatch loop de comunicaciones (cada N segundos).
"""

import asyncio
import logging

from app.core.database import AsyncSessionLocal
from app.core.logging import setup_logging
from app.workers.comunicacion_dispatch import _communication_dispatch_loop
from app.workers.padron_sync import periodic_sync_loop

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_SECONDS = 60


async def main() -> None:
    """Bucle principal del worker: heartbeat + sync periódico + dispatch comunicaciones."""
    setup_logging()
    logger.info(
        "Worker iniciado — heartbeat cada %ss + sync periódico + dispatch comunicaciones",
        HEARTBEAT_INTERVAL_SECONDS,
    )

    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(_heartbeat_loop())
            tg.create_task(periodic_sync_loop())
            tg.create_task(_communication_dispatch_loop(AsyncSessionLocal))
    except asyncio.CancelledError:
        logger.info("Worker detenido por señal de cancelación")
    except KeyboardInterrupt:
        logger.info("Worker detenido por interrupción de teclado")
    except Exception as exc:
        logger.error("Worker error inesperado: %s", exc)


async def _heartbeat_loop() -> None:
    """Emitir heartbeat periódico mientras el worker esté activo."""
    while True:
        logger.debug("Worker heartbeat — sin novedades")
        await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
