"""Pydantic schemas for the Comunicacion domain.

All schemas enforce ``extra='forbid'`` (reject unknown fields) and
support ``from_attributes=True`` for ORM mapping.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoComunicacion


# ── Preview ──────────────────────────────────────────────────────────────────


class ComunicacionPreviewDestinatario(BaseModel):
    """A single recipient for preview with optional template variables."""

    entrada_padron_id: uuid.UUID
    template_vars: dict[str, str] | None = None

    model_config = ConfigDict(extra="forbid")


class ComunicacionPreviewRequest(BaseModel):
    """Request to preview a communication with template substitution."""

    asunto_template: str = Field(..., min_length=1, max_length=500)
    cuerpo_template: str = Field(..., min_length=1)
    destinatarios: list[ComunicacionPreviewDestinatario] = Field(
        ..., min_length=1,
    )

    model_config = ConfigDict(extra="forbid")


class ComunicacionPreviewItem(BaseModel):
    """A single preview entry with substituted text."""

    entrada_padron_id: uuid.UUID
    destinatario: str = Field(..., description="Ofuscated email")
    asunto: str
    cuerpo: str

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ComunicacionPreviewResponse(BaseModel):
    """Response containing previews for all recipients."""

    previews: list[ComunicacionPreviewItem]

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Enqueue ──────────────────────────────────────────────────────────────────


class ComunicacionEnviarRequest(BaseModel):
    """Request to enqueue a mass communication."""

    materia_id: uuid.UUID
    entrada_padron_ids: list[uuid.UUID] = Field(..., min_length=1)
    asunto_template: str = Field(..., min_length=1, max_length=500)
    cuerpo_template: str = Field(..., min_length=1)
    template_vars_defaults: dict[str, str] | None = None

    model_config = ConfigDict(extra="forbid")


class ComunicacionEnviarResponse(BaseModel):
    """Response after enqueuing a batch of communications."""

    lote_id: uuid.UUID
    cantidad: int

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Single communication ─────────────────────────────────────────────────────


class ComunicacionResponse(BaseModel):
    """Single communication record (safe for API response)."""

    id: uuid.UUID
    destinatario: str = Field(..., description="Ofuscated email")
    asunto: str
    estado: EstadoComunicacion
    lote_id: uuid.UUID
    enviado_at: datetime | None = None
    error_msg: str | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Lote ─────────────────────────────────────────────────────────────────────


class ComunicacionLoteItem(BaseModel):
    """Summary of a single lote."""

    lote_id: uuid.UUID
    total: int
    pendientes: int
    enviados: int
    errores: int
    cancelados: int

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ComunicacionLoteListResponse(BaseModel):
    """List of lote summaries."""

    lotes: list[ComunicacionLoteItem]

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ComunicacionLoteDetailResponse(BaseModel):
    """Detailed view of a lote with its communications."""

    lote_id: uuid.UUID
    total: int
    pendientes: int
    enviados: int
    errores: int
    cancelados: int
    comunicaciones: list[ComunicacionResponse]

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Approve / Reject ─────────────────────────────────────────────────────────


class AprobarLoteResponse(BaseModel):
    """Response after approving a lote."""

    aprobados: int

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class RechazarLoteResponse(BaseModel):
    """Response after rejecting a lote."""

    rechazados: int

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class CancelarResponse(BaseModel):
    """Response after cancelling an individual communication."""

    id: uuid.UUID
    estado: EstadoComunicacion

    model_config = ConfigDict(from_attributes=True, extra="forbid")
