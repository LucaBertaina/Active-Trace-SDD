"""Router for padron operations — roster import preview, confirm, version mgmt.

All endpoints are guarded by the ``calificaciones:importar`` permission
except version listing/detail which is scoped by assignment.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.version_padron_repository import VersionPadronRepository
from app.schemas.auth import CurrentUser
from app.schemas.padron import (
    ImportConfirmRequest,
    ImportConfirmResponse,
    ImportPreviewResponse,
    SyncMoodleRequest,
    SyncMoodleResponse,
    VaciarResponse,
    VersionDetalleOut,
    VersionPadronOut,
)
from app.services.padron_service import PadronService

router = APIRouter(prefix="/padron", tags=["padron"])


def _build_service(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> PadronService:
    """Build a ``PadronService`` with request-scoped dependencies."""
    version_repo = VersionPadronRepository(db)
    entrada_repo = EntradaPadronRepository(db)
    return PadronService(version_repo, entrada_repo, request)


# ══════════════════════════════════════════════════════════════════════════════
# Preview file
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/preview", response_model=ImportPreviewResponse)
async def preview_import_file(
    file: UploadFile,
    service: PadronService = Depends(_build_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> ImportPreviewResponse:
    """Preview an XLSX/CSV roster file before importing.

    Returns the first 20 rows, detected columns, and any warnings
    (invalid emails, missing columns).
    """
    file_bytes = await file.read()
    return await service.preview_file(file_bytes, file.filename or "archivo")


# ══════════════════════════════════════════════════════════════════════════════
# Confirm import
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/import", response_model=ImportConfirmResponse)
async def confirm_import_file(
    file: UploadFile,
    materia_id: uuid.UUID = Query(...),
    cohorte_id: uuid.UUID = Query(...),
    service: PadronService = Depends(_build_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> ImportConfirmResponse:
    """Confirm and execute a roster import.

    Creates a new ``VersionPadron`` with all parsed entries.
    Requires the same file to be re-uploaded (stateless design).

    The materia_id and cohorte_id are passed as query parameters since
    the body is ``multipart/form-data``.
    """
    file_bytes = await file.read()
    data = ImportConfirmRequest(materia_id=materia_id, cohorte_id=cohorte_id)
    return await service.confirm_import(
        data, file_bytes, file.filename or "archivo"
    )


# ══════════════════════════════════════════════════════════════════════════════
# List versions
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/versiones", response_model=list[VersionPadronOut])
async def list_versiones(
    materia_id: uuid.UUID = Query(...),
    cohorte_id: uuid.UUID | None = Query(None),
    service: PadronService = Depends(_build_service),
) -> list[VersionPadronOut]:
    """List all versions for a given materia (and optional cohorte)."""
    return await service.list_versions(materia_id, cohorte_id)


# ══════════════════════════════════════════════════════════════════════════════
# Version detail
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/versiones/{version_id}", response_model=VersionDetalleOut)
async def get_version_detail(
    version_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    service: PadronService = Depends(_build_service),
) -> VersionDetalleOut:
    """Get a version's metadata and its paginated entries."""
    return await service.get_version_detail(version_id, page, page_size)


# ══════════════════════════════════════════════════════════════════════════════
# Activate version
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/versiones/{version_id}/activar", response_model=VersionPadronOut)
async def activate_version(
    version_id: uuid.UUID,
    service: PadronService = Depends(_build_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> VersionPadronOut:
    """Activate a specific version, deactivating all others for the same materia."""
    return await service.activate_version(version_id)


# ══════════════════════════════════════════════════════════════════════════════
# Vaciar materia
# ══════════════════════════════════════════════════════════════════════════════


@router.delete("/materia/{materia_id}/vaciar", response_model=VaciarResponse)
async def vaciar_materia(
    materia_id: uuid.UUID,
    confirm: bool = Query(False),
    service: PadronService = Depends(_build_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> VaciarResponse:
    """Soft-delete all padron versions for a materia.

    Requires ``?confirm=true`` to prevent accidental data loss.
    PROFESOR can only delete their own versions.
    """
    return await service.vaciar_materia(materia_id, confirm=confirm)


# ══════════════════════════════════════════════════════════════════════════════
# Sync from Moodle
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/sync-moodle", response_model=SyncMoodleResponse)
async def sync_from_moodle(
    body: SyncMoodleRequest,
    service: PadronService = Depends(_build_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> SyncMoodleResponse:
    """Trigger an on-demand Moodle sync for a materia.

    Creates a new version from Moodle WS enrolled users. Requires
    Moodle to be configured for the tenant.
    """
    return await service.sync_from_moodle(body)


__all__ = ["router"]
