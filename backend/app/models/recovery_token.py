"""RecoveryToken ORM model — single-use password recovery tokens.

Each ``RecoveryToken`` record tracks a single-use token for password reset.
Tokens expire after a configurable window (default 15 minutes).
"""

import uuid
from datetime import datetime

from sqlalchemy import TIMESTAMP, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RecoveryToken(Base):
    """A single-use password recovery token.

    Attributes:
        id: UUID primary key.
        token: Unique recovery token string — indexed for fast lookup.
        user_id: FK → user.id (the token owner).
        expires_at: When this token naturally expires.
        used_at: When the token was consumed (nullable — NULL = still valid).
        created_at: When the record was created.
    """

    __tablename__ = "recovery_token"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    token: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False,
    )
    used_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), nullable=False,
    )

    def __repr__(self) -> str:
        return f"<RecoveryToken id={self.id} user_id={self.user_id}>"
