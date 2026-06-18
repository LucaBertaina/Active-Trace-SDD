"""Tarea and ComentarioTarea ORM models — internal task management.

``Tarea`` represents an internal task that can be assigned, delegated,
and tracked through state transitions (Pendiente → En progreso → Resuelta).
Each tarea supports comments (``ComentarioTarea``) for thread-based communication.

Both models inherit ``TimeStampedMixin`` (UUID PK, created_at, updated_at,
deleted_at) and ``TenantScopedMixin`` (tenant_id FK → tenant.id).
"""

from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoTarea, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Tarea(Base, TimeStampedMixin, TenantScopedMixin):
    """An internal task with assignee, state, and comments.

    Attributes:
        materia_id: Optional FK → materia.id (nullable).
        asignado_a: FK → user.id — who must resolve the task.
        asignado_por: FK → user.id — who created/reassigned the task.
        estado: Current state (Pendiente, En progreso, Resuelta, Cancelada).
        descripcion: Task description / instructions.
        contexto_id: Optional generic UUID reference (no FK constraint).
    """

    __tablename__ = "tarea"

    materia_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materia.id", ondelete="SET NULL"), nullable=True,
    )
    asignado_a: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    asignado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    estado: Mapped[EstadoTarea] = mapped_column(
        SAEnum(EstadoTarea, name="estado_tarea", create_constraint=True, values_callable=enum_value),
        nullable=False, default=EstadoTarea.PENDIENTE,
    )
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    contexto_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True,
    )


class ComentarioTarea(Base, TimeStampedMixin, TenantScopedMixin):
    """A comment on an internal task (append-only).

    Attributes:
        tarea_id: FK → tarea.id — the task this comment belongs to.
        autor_id: FK → user.id — who wrote the comment.
        texto: The comment body text.
    """

    __tablename__ = "comentario_tarea"

    tarea_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tarea.id", ondelete="CASCADE"), nullable=False,
    )
    autor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    texto: Mapped[str] = mapped_column(Text, nullable=False)
