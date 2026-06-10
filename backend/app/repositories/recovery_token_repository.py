"""RecoveryToken repository — persistence for single-use password recovery tokens.

Each ``RecoveryToken`` record is a single-use token used in the "forgot
password" flow.  The repository supports creating, looking up by token
value, and marking as used.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.recovery_token import RecoveryToken
from app.repositories.base import BaseRepository


class RecoveryTokenRepository(BaseRepository[RecoveryToken]):
    """Repository for ``RecoveryToken`` records.

    This repository is **not** tenant-scoped (tokens are associated with
    a user, who is already tenant-scoped).
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, tenant_id=None)

    @property
    def _model(self) -> type[RecoveryToken]:
        return RecoveryToken

    # ── Custom query methods ─────────────────────────────────────────────

    async def create(
        self,
        user_id: uuid.UUID,
        token: str,
        expires_at: datetime,
    ) -> RecoveryToken:
        """Persist a new ``RecoveryToken`` record.

        Args:
            user_id: FK to the owning user.
            token: The unique recovery token string.
            expires_at: Timestamp when the token expires.

        Returns:
            The newly created ``RecoveryToken`` instance.
        """
        entity = RecoveryToken(token=token, user_id=user_id, expires_at=expires_at)
        return await super().create(entity)

    async def find_by_token(self, token: str) -> RecoveryToken | None:
        """Look up a recovery token by its value."""
        query = select(RecoveryToken).where(RecoveryToken.token == token)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def mark_used(self, token: str) -> None:
        """Set ``used_at`` on the recovery token with the given value.

        Idempotent: if already used, the timestamp is simply overwritten.
        """
        stmt = (
            update(RecoveryToken)
            .where(RecoveryToken.token == token)
            .values(used_at=func.now())
        )
        await self.session.execute(stmt)


__all__ = ["RecoveryTokenRepository"]
