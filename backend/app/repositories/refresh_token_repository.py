"""RefreshToken repository — persistence for JWT refresh rotation and reuse detection.

Each ``RefreshToken`` record tracks a single JWT refresh token by its ``jti``.
The repository supports creating, looking up, marking as used (single-token),
and bulk-revoking all tokens for a given user (reuse-detection response).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken
from app.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    """Repository for ``RefreshToken`` records.

    This repository is **not** tenant-scoped because refresh tokens are
    associated with a user (who is already tenant-scoped).  The ``tenant_id``
    is resolved indirectly via the user FK.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, tenant_id=None)

    @property
    def _model(self) -> type[RefreshToken]:
        return RefreshToken

    # ── Custom query methods ─────────────────────────────────────────────

    async def create(
        self,
        jti: str,
        user_id: uuid.UUID,
        expires_at: datetime,
    ) -> RefreshToken:
        """Persist a new ``RefreshToken`` record.

        Args:
            jti: Unique JWT ID (from the refresh token claim).
            user_id: FK to the owning user.
            expires_at: Timestamp when the token naturally expires.

        Returns:
            The newly created ``RefreshToken`` instance.
        """
        entity = RefreshToken(jti=jti, user_id=user_id, expires_at=expires_at)
        return await super().create(entity)

    async def find_by_jti(self, jti: str) -> RefreshToken | None:
        """Look up a refresh token by its ``jti``."""
        query = select(RefreshToken).where(RefreshToken.jti == jti)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def mark_used(self, jti: str) -> None:
        """Set ``used_at`` on the refresh token with the given ``jti``.

        Idempotent: if already used, the timestamp is simply overwritten
        with the current time.
        """
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.jti == jti)
            .values(used_at=func.now())
        )
        await self.session.execute(stmt)

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        """Revoke (mark used) ALL currently-unused refresh tokens for a user.

        This is the reuse-detection response: when a used JTI is presented
        again, we revoke every outstanding session for that user.
        """
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.used_at.is_(None),
            )
            .values(used_at=func.now())
        )
        await self.session.execute(stmt)


__all__ = ["RefreshTokenRepository"]
