"""Pydantic schemas for análisis / atrasados module.

All request/response schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas also use ``from_attributes=True`` for ORM serialization.

See ``specs/`` in the C-11 change set for full requirements.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ══════════════════════════════════════════════════════════════════════════════
# Alumnos atrasados (F2.2)
# ══════════════════════════════════════════════════════════════════════════════


class ActividadEstado(BaseModel):
    """Status of a single activity for a student."""

    model_config = ConfigDict(extra="forbid")

    actividad_nombre: str
    nota: str | None = None
    es_numerica: bool = False
    aprobado: bool | None = None
    tipo_atraso: str | None = None  # "faltante" | "bajo_umbral" | None


class AtrasadoResponse(BaseModel):
    """A student that is behind (atrasado) with details."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    entrada_padron_id: uuid.UUID
    nombre: str
    apellidos: str
    email: str
    comision: str | None = None
    actividades_faltantes: list[str] = []
    actividades_no_aprobadas: list[ActividadEstado] = []
    es_atrasado: bool = True


# ══════════════════════════════════════════════════════════════════════════════
# Ranking (F2.3)
# ══════════════════════════════════════════════════════════════════════════════


class RankingEntry(BaseModel):
    """A student's rank by approved activities count."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    entrada_padron_id: uuid.UUID
    nombre: str
    apellidos: str
    comision: str | None = None
    approved_count: int
    total_activities: int


# ══════════════════════════════════════════════════════════════════════════════
# Reportes rápidos (F2.4)
# ══════════════════════════════════════════════════════════════════════════════


class ReporteResponse(BaseModel):
    """Consolidated academic metrics for a subject."""

    model_config = ConfigDict(extra="forbid")

    total_alumnos: int = 0
    actividades_detectadas: int = 0
    tasa_aprobacion: float | None = None
    atrasados_count: int = 0
    mensaje_info: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Notas finales (F2.5)
# ══════════════════════════════════════════════════════════════════════════════


class ActividadDetalle(BaseModel):
    """Detail of a single activity grade."""

    model_config = ConfigDict(extra="forbid")

    actividad_nombre: str
    nota: str | None = None
    es_numerica: bool = False
    aprobado: bool | None = None


class NotaFinalEntry(BaseModel):
    """Aggregated final grade for a student."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    entrada_padron_id: uuid.UUID
    nombre: str
    apellidos: str
    comision: str | None = None
    actividades: list[ActividadDetalle] = []
    nota_final: float | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Monitores (F2.7, F2.8, F2.9)
# ══════════════════════════════════════════════════════════════════════════════


class MonitorEntry(BaseModel):
    """A student entry in the monitor view."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    entrada_padron_id: uuid.UUID
    nombre: str
    apellidos: str
    email: str
    comision: str | None = None
    regional: str | None = None
    materia_id: uuid.UUID | None = None
    materia_nombre: str | None = None
    status: str = "Sin datos"  # "Al día" | "Atrasado" | "Sin datos"


class FiltrosMonitor(BaseModel):
    """Filter parameters for the monitor endpoints."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID | None = None
    regional: str | None = None
    comision: str | None = None
    search: str | None = None
    estado: str | None = None  # "al_dia" | "atrasado" | "sin_datos"
    minimo_aprobadas: int | None = None
    fecha_desde: datetime | None = None
    fecha_hasta: datetime | None = None
    limit: int = 50
    offset: int = 0


class MonitorResponse(BaseModel):
    """Paginated monitor response."""

    model_config = ConfigDict(extra="forbid")

    items: list[MonitorEntry] = []
    total: int = 0
    limit: int = 50
    offset: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# Exportar TPs sin corregir (F2.6)
# ══════════════════════════════════════════════════════════════════════════════


class SinCorregirEntry(BaseModel):
    """A student TP that is finished but not corrected."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    entrada_padron_id: uuid.UUID
    nombre: str
    apellidos: str
    email: str
    comision: str | None = None
    actividad_nombre: str
    fecha_finalizacion: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Request helpers
# ══════════════════════════════════════════════════════════════════════════════


class AnalisisQueryParams(BaseModel):
    """Common query parameters for analysis endpoints."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    comision: str | None = None
    search: str | None = None
    actividad_nombre: str | None = None


__all__ = [
    "ActividadDetalle",
    "ActividadEstado",
    "AnalisisQueryParams",
    "AtrasadoResponse",
    "FiltrosMonitor",
    "MonitorEntry",
    "MonitorResponse",
    "NotaFinalEntry",
    "RankingEntry",
    "ReporteResponse",
    "SinCorregirEntry",
]
