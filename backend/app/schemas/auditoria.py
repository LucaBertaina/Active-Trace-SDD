"""Pydantic schemas for panel de auditoria endpoints (C-19).

All schemas use ``extra='forbid'`` to reject unknown fields.
``AuditLogResponse`` lives here (not in the router) to avoid
circular imports between ``dependencies → schemas → router``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    """Individual audit log entry returned by the API."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    fecha_hora: datetime
    actor_id: uuid.UUID
    impersonado_id: uuid.UUID | None = None
    materia_id: uuid.UUID | None = None
    accion: str
    detalle: dict | None = None
    filas_afectadas: int = 0
    ip: str
    user_agent: str | None = None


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
