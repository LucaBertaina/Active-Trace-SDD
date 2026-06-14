"""Pydantic v2 schemas for the Evaluaciones y Coloquios module.

All request schemas use ``extra='forbid'`` to reject unknown fields.
All response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import EstadoReserva, TipoEvaluacion


# ══════════════════════════════════════════════════════════════════════════════
# Turno schemas
# ══════════════════════════════════════════════════════════════════════════════


class TurnoCreate(BaseModel):
    """Schema for creating a turno within an evaluacion."""

    model_config = ConfigDict(extra="forbid")

    fecha_hora: datetime
    cupo_maximo: int = 1


class TurnoResponse(BaseModel):
    """Schema for turno response, with derived cupos_ocupados."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    evaluacion_id: uuid.UUID
    fecha_hora: datetime
    cupo_maximo: int
    cupos_ocupados: int = 0
    created_at: datetime | None = None
    deleted_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Evaluacion (convocatoria) schemas
# ══════════════════════════════════════════════════════════════════════════════


class EvaluacionCreate(BaseModel):
    """Schema for creating an evaluacion with optional turnos."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    tipo: TipoEvaluacion
    instancia: str
    dias_disponibles: int = 0
    turnos: list[TurnoCreate] = []


class EvaluacionResponse(BaseModel):
    """Schema for evaluacion response (basic fields)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    tipo: TipoEvaluacion
    instancia: str
    dias_disponibles: int
    created_at: datetime | None = None
    deleted_at: datetime | None = None
    turnos: list[TurnoResponse] = []


class EvaluacionListResponse(BaseModel):
    """Schema for listing evaluaciones with operational metrics."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    tipo: TipoEvaluacion
    instancia: str
    dias_disponibles: int
    created_at: datetime | None = None
    deleted_at: datetime | None = None
    convocados: int = 0
    reservas_activas: int = 0
    cupos_libres: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# Reserva schemas
# ══════════════════════════════════════════════════════════════════════════════


class ReservaCreate(BaseModel):
    """Schema for creating a reservation (student books a turno)."""

    model_config = ConfigDict(extra="forbid")

    turno_id: uuid.UUID


class ReservaResponse(BaseModel):
    """Schema for reservation response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    turno_id: uuid.UUID
    alumno_id: uuid.UUID
    estado: EstadoReserva
    created_at: datetime | None = None
    deleted_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Resultado schemas
# ══════════════════════════════════════════════════════════════════════════════


class ResultadoCreate(BaseModel):
    """Schema for registering a single result."""

    model_config = ConfigDict(extra="forbid")

    alumno_id: uuid.UUID
    nota_final: str


class ResultadoBatchCreate(BaseModel):
    """Schema for batch registration of results."""

    model_config = ConfigDict(extra="forbid")

    items: list[ResultadoCreate]


class ResultadoResponse(BaseModel):
    """Schema for result response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    evaluacion_id: uuid.UUID
    alumno_id: uuid.UUID
    nota_final: str
    created_at: datetime | None = None
    deleted_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Metricas schemas
# ══════════════════════════════════════════════════════════════════════════════


class MetricasResponse(BaseModel):
    """Schema for consolidated metrics response."""

    model_config = ConfigDict(from_attributes=True)

    total_alumnos: int = 0
    instancias_activas: int = 0
    reservas_activas: int = 0
    notas_registradas: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# Fecha Academica schemas
# ══════════════════════════════════════════════════════════════════════════════


class FechaAcademicaCreate(BaseModel):
    """Schema for creating a fecha academica."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    tipo: TipoEvaluacion
    numero: int
    periodo: str
    fecha: date
    titulo: str


class FechaAcademicaUpdate(BaseModel):
    """Schema for updating a fecha academica (all fields optional)."""

    model_config = ConfigDict(extra="forbid")

    tipo: TipoEvaluacion | None = None
    numero: int | None = None
    periodo: str | None = None
    fecha: date | None = None
    titulo: str | None = None


class FechaAcademicaResponse(BaseModel):
    """Schema for fecha academica response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    tipo: TipoEvaluacion
    numero: int
    periodo: str
    fecha: date
    titulo: str
    created_at: datetime | None = None
    deleted_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Padron Coloquio schemas
# ══════════════════════════════════════════════════════════════════════════════


class PadronColoquioImport(BaseModel):
    """Schema for importing students into an evaluacion's padron."""

    model_config = ConfigDict(extra="forbid")

    alumno_ids: list[uuid.UUID]


class ConvocadoResponse(BaseModel):
    """Schema for a convened student response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    alumno_id: uuid.UUID
    nombre: str = ""
    apellidos: str = ""
    email: str = ""
    created_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Agenda schemas
# ══════════════════════════════════════════════════════════════════════════════


class AgendaItemResponse(BaseModel):
    """Schema for an agenda item (reservation with details)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    turno_id: uuid.UUID
    alumno_id: uuid.UUID
    estado: EstadoReserva
    fecha_hora: datetime | None = None
    materia_nombre: str = ""
    instancia: str = ""
    tipo: str = ""
    alumno_nombre: str = ""
    alumno_apellidos: str = ""
    created_at: datetime | None = None
