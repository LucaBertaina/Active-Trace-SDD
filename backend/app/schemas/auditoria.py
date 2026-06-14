"""Pydantic schemas for panel de auditoria endpoints (C-19).

All schemas use ``extra='forbid'`` to reject unknown fields.
"""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.api.v1.routers.audit_log import AuditLogResponse


class AccionesPorDiaItem(BaseModel):
    """A single day's aggregated action count."""

    model_config = ConfigDict(extra="forbid")

    fecha: date
    total: int


class EstadoComunicacionItem(BaseModel):
    """Communication status distribution for a sender/materia pair."""

    model_config = ConfigDict(extra="forbid")

    enviado_por: uuid.UUID
    materia_id: uuid.UUID | None = None
    estado: str
    total: int


class InteraccionItem(BaseModel):
    """Usage interaction count for an actor/materia/action combination."""

    model_config = ConfigDict(extra="forbid")

    actor_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    accion: str
    total: int


class UltimasAccionesResponse(BaseModel):
    """Paginated response for the latest actions endpoint."""

    model_config = ConfigDict(extra="forbid")

    items: list[AuditLogResponse]
    total: int
    limit: int
