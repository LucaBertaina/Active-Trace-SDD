"""Pydantic schemas for RBAC — role/permission DTOs.

All schemas use ``extra='forbid'`` so that unknown fields in requests or
responses are rejected at the validation boundary.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ══════════════════════════════════════════════════════════════════════════════
# Rol
# ══════════════════════════════════════════════════════════════════════════════


class RolResponse(BaseModel):
    """Response model for a single role."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    nombre: str
    descripcion: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Permiso
# ══════════════════════════════════════════════════════════════════════════════


class PermisoResponse(BaseModel):
    """Response model for a single permission."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    codigo: str
    modulo: str
    accion: str
    descripcion: str
    is_active: bool


# ══════════════════════════════════════════════════════════════════════════════
# RolPermiso
# ══════════════════════════════════════════════════════════════════════════════


class RolPermisoResponse(BaseModel):
    """Response model for a role-permission assignment."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    rol_id: uuid.UUID
    permiso_id: uuid.UUID
    alcance: str


class PermisoEnRolResponse(BaseModel):
    """A permission as it appears inside a role detail — includes alcance."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    codigo: str
    modulo: str
    accion: str
    descripcion: str
    alcance: str


class RolConPermisosResponse(BaseModel):
    """Role detail with its associated permissions."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    nombre: str
    descripcion: str
    is_active: bool
    permisos: list[PermisoEnRolResponse]
