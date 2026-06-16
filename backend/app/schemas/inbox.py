"""Pydantic schemas for inbox (internal messaging) endpoints.

Schemas for creating threads, listing inbox, reading thread detail,
and responding to existing threads.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ══════════════════════════════════════════════════════════════════════════════
# Request schemas
# ══════════════════════════════════════════════════════════════════════════════


class HiloCreate(BaseModel):
    """Request schema for creating a new conversation thread."""

    model_config = ConfigDict(extra="forbid")

    asunto: str = Field(..., max_length=200)
    participantes: list[uuid.UUID] = Field(..., min_length=1)
    contenido: str = Field(..., min_length=1)


class MensajeCreate(BaseModel):
    """Request schema for responding to an existing thread."""

    model_config = ConfigDict(extra="forbid")

    contenido: str = Field(..., min_length=1)


# ══════════════════════════════════════════════════════════════════════════════
# Response schemas
# ══════════════════════════════════════════════════════════════════════════════


class MensajeResponse(BaseModel):
    """A single message within a thread."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    hilo_id: uuid.UUID
    remitente_id: uuid.UUID
    contenido: str
    leido_at: datetime | None = None
    created_at: datetime


class HiloParticipanteInfo(BaseModel):
    """Minimal user info for a thread participant."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    nombre: str
    apellidos: str


class HiloDetalle(BaseModel):
    """Full thread detail with messages and participant info."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    asunto: str
    participantes: list[HiloParticipanteInfo]
    mensajes: list[MensajeResponse]
    created_at: datetime
    updated_at: datetime


class UltimoMensajeInfo(BaseModel):
    """Summary info for the last message in a thread (inbox list)."""

    model_config = ConfigDict(extra="forbid")

    fecha: datetime
    remitente_id: uuid.UUID
    remitente_nombre: str
    contenido_preview: str = ""


class HiloListResponse(BaseModel):
    """Thread summary for inbox listing."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    asunto: str
    cantidad_mensajes: int = 0
    no_leidos: int = 0
    ultimo_mensaje: UltimoMensajeInfo | None = None
    updated_at: datetime


class HiloCreateResponse(BaseModel):
    """Response after creating a new thread."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    asunto: str
    participantes: list[uuid.UUID]
    created_at: datetime


class MensajeCreateResponse(BaseModel):
    """Response after posting a new message."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    hilo_id: uuid.UUID
    remitente_id: uuid.UUID
    contenido: str
    leido_at: datetime | None = None
    created_at: datetime


__all__ = [
    "HiloCreate",
    "HiloCreateResponse",
    "HiloDetalle",
    "HiloListResponse",
    "HiloParticipanteInfo",
    "MensajeCreate",
    "MensajeCreateResponse",
    "MensajeResponse",
    "UltimoMensajeInfo",
]
