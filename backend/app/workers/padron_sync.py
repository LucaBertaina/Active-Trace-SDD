"""Worker task — scheduled nocturnal Moodle sync for all tenants.

Runs periodically (default every 6 hours) and for each tenant with
Moodle configured, syncs the enrolled users for each active materia.

Materias modified by a human in the last 24 hours are skipped to
avoid overwriting manual imports.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.integrations.moodle_ws import MoodleClient
from app.models.padron import VersionPadron
from app.models.tenant import Tenant
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.version_padron_repository import VersionPadronRepository

logger = logging.getLogger(__name__)

HUMAN_MODIFIED_WINDOW_HOURS = 24


def get_sync_interval() -> float:
    """Read the Moodle sync interval from settings, defaulting to 6 hours."""
    try:
        from app.core.config import get_settings

        return float(get_settings().MOODLE_SYNC_INTERVAL_HOURS)
    except Exception:
        return 6.0

# ══════════════════════════════════════════════════════════════════════════════
# Per-materia sync
# ══════════════════════════════════════════════════════════════════════════════


async def sync_materia_from_moodle(
    materia_id,
    moodle_course_id: int,
    tenant_id,
    session,
) -> dict:
    """Sync a single materia from Moodle.

    Returns a dict with sync stats.
    """
    from app.core.security import encrypt_value, hash_email
    from app.models.padron import EntradaPadron

    version_repo = VersionPadronRepository(session)
    entrada_repo = EntradaPadronRepository(session)

    # Check if human-modified in last 24h
    versions = await version_repo.get_by_materia(materia_id)
    for v in versions:
        if v.cargado_at and v.cargado_at > datetime.now(timezone.utc) - timedelta(hours=HUMAN_MODIFIED_WINDOW_HOURS):
            logger.info(
                "Skipping materia %s — human-modified within %dh",
                materia_id, HUMAN_MODIFIED_WINDOW_HOURS,
            )
            return {"materia_id": str(materia_id), "status": "skipped", "reason": "human_modified"}

    try:
        client = MoodleClient(str(tenant_id))
        moodle_users = await client.get_enrolled_users(moodle_course_id)
    except Exception as exc:
        logger.error("Moodle sync failed for materia %s: %s", materia_id, exc)
        return {"materia_id": str(materia_id), "status": "error", "reason": str(exc)}

    if not moodle_users:
        logger.warning("No Moodle users found for materia %s", materia_id)
        return {"materia_id": str(materia_id), "status": "no_users"}

    # Create version
    version = VersionPadron(
        materia_id=materia_id,
        cohorte_id=None,
        activa=True,
        cargado_por=None,  # system user
        tenant_id=tenant_id,
    )
    session.add(version)
    await session.flush()

    total = 0
    for mu in moodle_users:
        email = (mu.get("email") or "").strip()
        if not email:
            continue
        fullname = (mu.get("fullname") or "").strip()
        moodle_id = mu.get("id")
        parts = fullname.split(" ", 1)
        apellido = parts[0] if parts else ""
        nombre = parts[1] if len(parts) > 1 else ""
        if not apellido:
            apellido = mu.get("lastname", "")
        if not nombre:
            nombre = mu.get("firstname", "")
        if not apellido and not nombre:
            nombre = email.split("@")[0]
            apellido = "."

        email_hash = hash_email(email)
        encrypted = encrypt_value(email)

        entrada = EntradaPadron(
            version_id=version.id,
            legajo=str(moodle_id),
            apellidos=apellido,
            nombre=nombre,
            email=encrypted,
            email_hash=email_hash,
            dni=None,
            usuario_id=None,
            tenant_id=tenant_id,
        )
        session.add(entrada)
        total += 1

    await session.flush()

    # Deactivate previous versions
    other = await version_repo.get_active_by_materia(materia_id, cohorte_id=None)
    for ov in other:
        if ov.id != version.id:
            ov.activa = False

    await session.flush()
    logger.info("Moodle sync OK for materia %s: %d users", materia_id, total)
    return {"materia_id": str(materia_id), "status": "ok", "users": total}


# ══════════════════════════════════════════════════════════════════════════════
# Full sync cycle
# ══════════════════════════════════════════════════════════════════════════════


async def run_sync_cycle() -> list[dict]:
    """Run a full sync cycle for all tenants with Moodle configured.

    Returns:
        List of per-materia sync result dicts.
    """
    results: list[dict] = []
    session = AsyncSessionLocal()
    try:
        # Get all tenants
        result = await session.execute(select(Tenant).where(Tenant.deleted_at.is_(None)))
        tenants = result.unique().scalars().all()

        for tenant in tenants:
            tenant_id = tenant.id
            logger.info("Processing tenant %s", tenant_id)

            # Check Moodle config
            from app.core.config import get_settings
            settings = get_settings()
            moodle_url = getattr(settings, "MOODLE_WS_URL", "")
            moodle_token = getattr(settings, "MOODLE_WS_TOKEN", "")
            if not moodle_url or not moodle_token:
                logger.info("Tenant %s: Moodle not configured, skipping", tenant_id)
                continue

            # Get all materias for this tenant
            from app.models.materia import Materia
            materias_result = await session.execute(
                select(Materia).where(
                    Materia.tenant_id == tenant_id,
                    Materia.deleted_at.is_(None),
                )
            )
            materias = materias_result.unique().scalars().all()

            for materia in materias:
                moodle_course_id = getattr(materia, "moodle_course_id", None)
                if moodle_course_id is None:
                    continue

                result = await sync_materia_from_moodle(
                    materia.id,
                    int(moodle_course_id),
                    tenant_id,
                    session,
                )
                results.append(result)

        await session.commit()
    except Exception as exc:
        logger.error("Sync cycle failed: %s", exc)
        await session.rollback()
    finally:
        await session.close()

    return results


# ══════════════════════════════════════════════════════════════════════════════
# Background loop
# ══════════════════════════════════════════════════════════════════════════════


async def periodic_sync_loop(interval_hours: float | None = None) -> None:
    """Run the sync cycle periodically.

    This coroutine runs indefinitely. It executes one sync cycle,
    then sleeps for ``interval_hours`` and repeats.

    Args:
        interval_hours: Hours between sync cycles. If ``None``, reads
            from ``MOODLE_SYNC_INTERVAL_HOURS`` env var (default 6).
    """
    if interval_hours is None:
        interval_hours = get_sync_interval()
    logger.info("Periodic Moodle sync started (interval=%sh)", interval_hours)
    while True:
        try:
            logger.info("Starting sync cycle")
            results = await run_sync_cycle()
            ok = sum(1 for r in results if r.get("status") == "ok")
            errors = sum(1 for r in results if r.get("status") == "error")
            logger.info("Sync cycle complete: %d OK, %d errors", ok, errors)
        except asyncio.CancelledError:
            logger.info("Periodic sync cancelled")
            raise
        except Exception as exc:
            logger.error("Unhandled error in sync cycle: %s", exc)

        await asyncio.sleep(interval_hours * 3600)
