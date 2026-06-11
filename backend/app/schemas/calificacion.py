"""Pydantic schemas for calificaciones and umbral operations.

Covers: calificacion CRUD, import preview/confirm, finalización preview,
umbral materia CRUD.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ══════════════════════════════════════════════════════════════════════════════
# Calificacion
# ══════════════════════════════════════════════════════════════════════════════


class CalificacionCreate(BaseModel):
    """Request to create a single manual calificacion."""

    model_config = ConfigDict(extra="forbid")

    entrada_padron_id: uuid.UUID
    materia_id: uuid.UUID
    actividad_nombre: str
    nota: str
    es_numerica: bool
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None


class CalificacionUpdate(BaseModel):
    """Request to update an existing calificacion (partial)."""

    model_config = ConfigDict(extra="forbid")

    nota: str | None = None
    es_numerica: bool | None = None
    actividad_nombre: str | None = None


class CalificacionResponse(BaseModel):
    """Calificacion in API responses with computed ``aprobado`` field."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    materia_id: uuid.UUID
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    entrada_padron_id: uuid.UUID
    actividad_nombre: str
    nota: str
    es_numerica: bool
    origen: str
    metadata_: dict | None = None
    cargado_por: uuid.UUID
    importado_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    aprobado: bool


# ══════════════════════════════════════════════════════════════════════════════
# UmbralMateria
# ══════════════════════════════════════════════════════════════════════════════


class UmbralMateriaCreate(BaseModel):
    """Request to create or update an UmbralMateria."""

    model_config = ConfigDict(extra="forbid")

    asignacion_id: uuid.UUID
    umbral_pct: int = 60
    valores_aprobatorios: list[str] = ["Satisfactorio", "Supera lo esperado"]


class UmbralMateriaUpdate(BaseModel):
    """Request to update an existing UmbralMateria."""

    model_config = ConfigDict(extra="forbid")

    umbral_pct: int | None = None
    valores_aprobatorios: list[str] | None = None


class UmbralMateriaResponse(BaseModel):
    """UmbralMateria in API responses."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    asignacion_id: uuid.UUID
    umbral_pct: int
    valores_aprobatorios: list[str]
    updated_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Import: preview
# ══════════════════════════════════════════════════════════════════════════════


class ActividadDetectada(BaseModel):
    """A detected activity column from the uploaded file."""

    model_config = ConfigDict(extra="forbid")

    nombre: str
    tipo: str  # "numerica" or "textual"
    valores_muestra: list[str] = []


class FilaPreviewCalificacion(BaseModel):
    """A single row preview from the uploaded calificaciones file."""

    model_config = ConfigDict(extra="forbid")

    fila: int
    apellido: str | None = None
    nombre: str | None = None
    email: str | None = None
    valores: dict[str, str] = {}  # actividad_nombre → valor


class AdvertenciaImport(BaseModel):
    """Warning message from the preview validation."""

    model_config = ConfigDict(extra="forbid")

    tipo: str
    mensaje: str
    filas: list[int] | None = None


class ImportPreviewResponse(BaseModel):
    """Response after previewing a calificaciones import file."""

    model_config = ConfigDict(extra="forbid")

    actividades_detectadas: list[ActividadDetectada]
    filas: list[FilaPreviewCalificacion] = []
    total_filas: int
    total_match: int = 0
    total_sin_match: int = 0
    advertencias: list[AdvertenciaImport] = []


# ══════════════════════════════════════════════════════════════════════════════
# Import: confirm
# ══════════════════════════════════════════════════════════════════════════════


class ImportConfirmRequest(BaseModel):
    """Request to confirm a calificaciones import."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    actividades_seleccionadas: list[str]


class ImportConfirmResponse(BaseModel):
    """Response after confirming a calificaciones import."""

    model_config = ConfigDict(extra="forbid")

    total_importadas: int
    total_saltadas: int = 0
    warnings: list[str] = []


# ══════════════════════════════════════════════════════════════════════════════
# Finalización preview
# ══════════════════════════════════════════════════════════════════════════════


class AlumnoSinCalificar(BaseModel):
    """A student whose activity is finalized but has no grade."""

    model_config = ConfigDict(extra="forbid")

    alumno_nombre: str
    actividad: str
    fecha_finalizacion: str


class PreviewFinalizacionResponse(BaseModel):
    """Response after previewing a finalización report."""

    model_config = ConfigDict(extra="forbid")

    alumnos_sin_calificar: list[AlumnoSinCalificar]
    total_sin_calificar: int
    total_alumnos: int


__all__ = [
    "ActividadDetectada",
    "AdvertenciaImport",
    "AlumnoSinCalificar",
    "CalificacionCreate",
    "CalificacionResponse",
    "CalificacionUpdate",
    "FilaPreviewCalificacion",
    "ImportConfirmRequest",
    "ImportConfirmResponse",
    "ImportPreviewResponse",
    "PreviewFinalizacionResponse",
    "UmbralMateriaCreate",
    "UmbralMateriaResponse",
    "UmbralMateriaUpdate",
]
