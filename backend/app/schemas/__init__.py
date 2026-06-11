"""Pydantic schemas for activia-trace.

All request schemas use ``extra='forbid'`` to reject unknown fields.
All response schemas use ``from_attributes=True`` for ORM serialization.
"""

from app.schemas.asignacion import (
    AsignacionCreate,
    AsignacionResponse,
    AsignacionUpdate,
    AsignacionVigenciaFilter,
)
from app.schemas.auth import CurrentUser
from app.schemas.estructura_academica import (
    CarreraCreate,
    CarreraResponse,
    CarreraUpdate,
    CohorteCreate,
    CohorteResponse,
    CohorteUpdate,
    MateriaCreate,
    MateriaResponse,
    MateriaUpdate,
)
from app.schemas.padron import (
    AdvertenciaImport,
    EntradaPadronOut,
    FilaPreview,
    ImportConfirmRequest,
    ImportConfirmResponse,
    ImportPreviewResponse,
    SyncMoodleRequest,
    SyncMoodleResponse,
    VaciarResponse,
    VersionDetalleOut,
    VersionPadronList,
    VersionPadronOut,
)
from app.schemas.usuarios import (
    UsuarioCreate,
    UsuarioEstadoUpdate,
    UsuarioListResponse,
    UsuarioResponse,
    UsuarioUpdate,
)

__all__ = [
    "AdvertenciaImport",
    "AsignacionCreate",
    "AsignacionResponse",
    "AsignacionUpdate",
    "AsignacionVigenciaFilter",
    "CurrentUser",
    "CarreraCreate",
    "CarreraUpdate",
    "CarreraResponse",
    "CohorteCreate",
    "CohorteUpdate",
    "CohorteResponse",
    "MateriaCreate",
    "MateriaUpdate",
    "MateriaResponse",
    "UsuarioCreate",
    "UsuarioEstadoUpdate",
    "UsuarioListResponse",
    "UsuarioResponse",
    "UsuarioUpdate",
    "VaciarResponse",
    "VersionDetalleOut",
    "VersionPadronList",
    "VersionPadronOut",
]
