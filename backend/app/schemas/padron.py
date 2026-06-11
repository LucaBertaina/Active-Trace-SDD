"""Pydantic schemas for padron (student roster) operations.

Covers: version listing, version detail, import preview, import confirm,
activate version, and vaciar materia.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field


# ══════════════════════════════════════════════════════════════════════════════
# VersionPadron — response
# ══════════════════════════════════════════════════════════════════════════════


class VersionPadronOut(BaseModel):
    """VersionPadron metadata in API responses."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    activa: bool
    cargado_por: uuid.UUID
    cargado_at: datetime
    created_at: datetime
    total_entradas: int | None = None


class VersionPadronList(BaseModel):
    """Paginated list of VersionPadron records."""

    model_config = ConfigDict(extra="forbid")

    items: list[VersionPadronOut]
    total: int


class EntradaPadronOut(BaseModel):
    """EntradaPadron in version detail responses (decrypted email)."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    version_id: uuid.UUID
    usuario_id: uuid.UUID | None = None
    legajo: str | None = None
    nombre: str
    apellidos: str
    email: str
    email_hash: str
    dni: str | None = None
    comision: str | None = None
    regional: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def tiene_usuario(self) -> bool:
        return self.usuario_id is not None


# ══════════════════════════════════════════════════════════════════════════════
# Import: preview
# ══════════════════════════════════════════════════════════════════════════════


class FilaPreview(BaseModel):
    """A single row preview from the uploaded file."""

    model_config = ConfigDict(extra="forbid")

    fila: int
    nombre: str | None = None
    apellidos: str | None = None
    email: str | None = None
    comision: str | None = None
    regional: str | None = None


class AdvertenciaImport(BaseModel):
    """Warning message from the preview validation."""

    model_config = ConfigDict(extra="forbid")

    tipo: str  # "email_invalido" | "sin_nombre" | "duplicado" | "muchas_filas"
    mensaje: str
    filas: list[int] | None = None


class ImportPreviewResponse(BaseModel):
    """Response after previewing an import file."""

    model_config = ConfigDict(extra="forbid")

    columnas_detectadas: list[str]
    filas: list[FilaPreview]
    total_filas: int
    advertencias: list[AdvertenciaImport]
    valido: bool  # True if no blocking errors


# ══════════════════════════════════════════════════════════════════════════════
# Import: confirm
# ══════════════════════════════════════════════════════════════════════════════


class ImportConfirmRequest(BaseModel):
    """Request to confirm an import."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    cohorte_id: uuid.UUID


class ImportConfirmResponse(BaseModel):
    """Response after confirming an import."""

    model_config = ConfigDict(extra="forbid")

    version_id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    total_entradas: int
    activa: bool
    advertencias: list[AdvertenciaImport] = []


# ══════════════════════════════════════════════════════════════════════════════
# Vaciar materia
# ══════════════════════════════════════════════════════════════════════════════


class VaciarResponse(BaseModel):
    """Response after vacating a materia's padron data."""

    model_config = ConfigDict(extra="forbid")

    versiones_afectadas: int
    entradas_afectadas: int
    materia_id: uuid.UUID


# ══════════════════════════════════════════════════════════════════════════════
# Versiones by materia
# ══════════════════════════════════════════════════════════════════════════════


class VersionDetalleOut(BaseModel):
    """Version detail with paginated entries."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    activa: bool
    cargado_por: uuid.UUID
    cargado_at: datetime
    created_at: datetime
    entries: list[EntradaPadronOut]
    total_entries: int
    page: int
    page_size: int


# ══════════════════════════════════════════════════════════════════════════════
# Sync Moodle
# ══════════════════════════════════════════════════════════════════════════════


class SyncMoodleRequest(BaseModel):
    """Request to trigger an on-demand Moodle sync."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    cohorte_id: uuid.UUID


class SyncMoodleResponse(BaseModel):
    """Response after a Moodle sync."""

    model_config = ConfigDict(extra="forbid")

    version_id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    total_entradas: int
    origen: str = "moodle_sync"


__all__ = [
    "AdvertenciaImport",
    "EntradaPadronOut",
    "FilaPreview",
    "ImportConfirmRequest",
    "ImportConfirmResponse",
    "ImportPreviewResponse",
    "SyncMoodleRequest",
    "SyncMoodleResponse",
    "VaciarResponse",
    "VersionDetalleOut",
    "VersionPadronList",
    "VersionPadronOut",
]
