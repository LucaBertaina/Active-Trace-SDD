"""RefreshToken ORM model — JWT refresh token rotation and reuse detection.

Each ``RefreshToken`` record tracks a single JWT refresh token. When a token
is used, ``used_at`` is set. If a used token is presented again, ALL refresh
tokens for that user are revoked (force re-login).
"""

import uuid
from datetime import datetime

from sqlalchemy import TIMESTAMP, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RefreshToken(Base):
    """A persisted JWT refresh token for rotation and reuse detection.

    Attributes:
        id: UUID primary key.
        jti: Unique JWT ID — indexed for fast lookup.
        user_id: FK → user.id (the token owner).
        expires_at: When this token naturally expires.
        used_at: When the token was consumed (nullable — NULL = still valid).
        created_at: When the record was created.
    """

    __tablename__ = "refresh_token"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    jti: Mapped[str] = mapped_column(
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
        return f"<RefreshToken jti={self.jti[:8]}... user_id={self.user_id}>"
