"""Worker dispatch loop for communication sending.

Implements an asyncio polling loop that picks up pending communications
using ``SELECT ... FOR UPDATE SKIP LOCKED`` and sends them via the
configured ``EmailSender``.
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.security import decrypt_value
from app.models.enums import EstadoComunicacion
from app.repositories.comunicacion_repository import ComunicacionRepository
from app.repositories.tenant import TenantRepository

logger = logging.getLogger(__name__)

# ── Configuration (can be overridden via settings later) ─────────────────────

DISPATCH_INTERVAL_SECONDS = 10
DISPATCH_BATCH_SIZE = 20
DISPATCH_TIMEOUT_MINUTES = 5


# ── Email sender abstraction ─────────────────────────────────────────────────


class EmailSender(ABC):
    """Abstract interface for sending emails."""

    @abstractmethod
    async def send(self, *, destinatario: str, asunto: str, cuerpo: str) -> bool:
        """Send an email.

        Args:
            destinatario: Recipient email address (plaintext).
            asunto: Subject line.
            cuerpo: Body text.

        Returns:
            True if the send succeeded, False otherwise.
        """
        ...


class MockEmailSender(EmailSender):
    """Mock email sender that logs and always succeeds."""

    async def send(self, *, destinatario: str, asunto: str, cuerpo: str) -> bool:
        logger.info(
            "Mock send — TO: %s | SUBJECT: %s | BODY: %s chars",
            destinatario, asunto, len(cuerpo),
        )
        return True


class SmtpEmailSender(EmailSender):
    """SMTP email sender — stub for future implementation.

    TODO: Implement SMTP connection with aiosmtplib when SMTP_HOST and
    SMTP_PORT settings are configured.
    """

    async def send(self, *, destinatario: str, asunto: str, cuerpo: str) -> bool:
        raise NotImplementedError("SMTP sender not implemented yet")


# ── Helper: get configured sender ───────────────────────────────────────────


def _get_email_sender() -> EmailSender:
    """Return the appropriate EmailSender implementation.

    Currently always returns MockEmailSender. SMTP support will be
    added when SMTP_HOST/SMTP_PORT settings are available.
    """
    return MockEmailSender()


# ── Dispatch loop ────────────────────────────────────────────────────────────


async def _communication_dispatch_loop(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Main dispatch loop: poll for pending communications and send them.

    Runs as an asyncio task within the worker's TaskGroup.

    Args:
        session_factory: Factory for creating async DB sessions.
    """
    sender = _get_email_sender()
    logger.info(
        "Communication dispatch loop started — interval=%ss, batch=%d, timeout=%dmin",
        DISPATCH_INTERVAL_SECONDS,
        DISPATCH_BATCH_SIZE,
        DISPATCH_TIMEOUT_MINUTES,
    )

    while True:
        try:
            await _dispatch_cycle(session_factory, sender)
        except asyncio.CancelledError:
            logger.info("Communication dispatch loop cancelled — shutting down")
            raise
        except Exception as exc:
            logger.error("Communication dispatch cycle error: %s", exc, exc_info=True)

        await asyncio.sleep(DISPATCH_INTERVAL_SECONDS)


async def _dispatch_cycle(
    session_factory: async_sessionmaker[AsyncSession],
    sender: EmailSender,
) -> None:
    """Single dispatch cycle.

    1. Handle stuck Enviando messages (timeout → Error).
    2. Fetch eligible Pendiente messages.
    3. Send each one.
    4. Update state accordingly.
    """
    async with session_factory() as session:
        repo = ComunicacionRepository(session)

        # ── 1. Handle stuck messages ──────────────────────────────────
        stuck = await repo.get_stuck_enviando(timeout_minutes=DISPATCH_TIMEOUT_MINUTES)
        for msg in stuck:
            msg.estado = EstadoComunicacion.ERROR
            msg.error_msg = f"Timeout: stuck in Enviando for >{DISPATCH_TIMEOUT_MINUTES}min"
            logger.warning(
                "Stuck communication %s marked as Error (timeout)",
                msg.id,
            )
        await session.flush()

        # ── 2. Fetch eligible messages per tenant ─────────────────────
        # For simplicity, iterate through tenants that have pending messages
        tenant_repo = TenantRepository(session)
        tenants = await tenant_repo.get_active()

        for tenant in tenants:
            requiere_aprobacion = bool(tenant.requiere_aprobacion_masiva)

            repo = ComunicacionRepository(session, tenant_id=tenant.id)
            pendientes = await repo.get_pendientes_para_despachar(
                tenant_id=tenant.id,
                batch_size=DISPATCH_BATCH_SIZE,
                requiere_aprobacion=requiere_aprobacion,
            )

            if not pendientes:
                continue

            processed = 0
            success_count = 0
            error_count = 0

            for msg in pendientes:
                try:
                    # ── Transition to Enviando ─────────────────────
                    msg.estado = EstadoComunicacion.ENVIANDO
                    await session.flush()

                    # ── Decrypt and send ───────────────────────────
                    email = decrypt_value(msg.destinatario)
                    ok = await sender.send(
                        destinatario=email,
                        asunto=msg.asunto,
                        cuerpo=msg.cuerpo,
                    )

                    if ok:
                        msg.estado = EstadoComunicacion.ENVIADO
                        msg.enviado_at = datetime.now(timezone.utc)
                        success_count += 1
                    else:
                        msg.estado = EstadoComunicacion.ERROR
                        msg.error_msg = "Send returned False"
                        error_count += 1

                except Exception as exc:
                    msg.estado = EstadoComunicacion.ERROR
                    msg.error_msg = str(exc)[:500]
                    error_count += 1
                    logger.error("Send error for %s: %s", msg.id, exc)

                processed += 1

            await session.flush()
            logger.info(
                "Dispatch cycle — tenant=%s: %d processed, %d ok, %d errors",
                tenant.id, processed, success_count, error_count,
            )
