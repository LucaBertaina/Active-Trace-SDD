"""Router for calificaciones and umbral operations.

Endpoints for grade listing, manual entry, file-based import (preview +
confirm), finalización preview, and pass-threshold (umbral) configuration.

All write operations are guarded by ``calificaciones:importar``.
Read operations are guarded by ``calificaciones:ver``.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.calificacion import (
    CalificacionCreate,
    CalificacionResponse,
    ImportConfirmRequest,
    ImportConfirmResponse,
    ImportPreviewResponse,
    PreviewFinalizacionResponse,
    UmbralMateriaResponse,
    UmbralMateriaUpdate,
)
from app.services.calificacion_service import CalificacionService
from app.services.import_service import ImportService
from app.services.umbral_service import UmbralService

router = APIRouter(prefix="/calificaciones", tags=["calificaciones"])

# ══════════════════════════════════════════════════════════════════════════════
# Dependency builders
# ══════════════════════════════════════════════════════════════════════════════


def _calificacion_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> CalificacionService:
    return CalificacionService(
        session=db,
        tenant_id=current_user.tenant_id,
        current_user_id=current_user.id,
    )


def _umbral_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> UmbralService:
    return UmbralService(
        session=db,
        tenant_id=current_user.tenant_id,
        current_user_id=current_user.id,
    )


def _import_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> ImportService:
    return ImportService(
        session=db,
        tenant_id=current_user.tenant_id,
        current_user_id=current_user.id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# List calificaciones
# ══════════════════════════════════════════════════════════════════════════════


@router.get("", response_model=list[CalificacionResponse])
async def listar_calificaciones(
    materia_id: uuid.UUID = Query(..., description="Filter by materia"),
    carrera_id: uuid.UUID | None = Query(None, description="Filter by carrera"),
    cohorte_id: uuid.UUID | None = Query(None, description="Filter by cohorte"),
    actividad_nombre: str | None = Query(None, description="Filter by activity name"),
    service: CalificacionService = Depends(_calificacion_service),
    _: None = Depends(require_permission("calificaciones:ver")),
) -> list[CalificacionResponse]:
    """List calificaciones with optional filters."""
    calificaciones = await service.listar(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        actividad_nombre=actividad_nombre,
    )

    return [
        CalificacionResponse(
            id=c.id,
            tenant_id=c.tenant_id,
            materia_id=c.materia_id,
            carrera_id=c.carrera_id,
            cohorte_id=c.cohorte_id,
            entrada_padron_id=c.entrada_padron_id,
            actividad_nombre=c.actividad_nombre,
            nota=c.nota,
            es_numerica=c.es_numerica,
            origen=c.origen.value if hasattr(c.origen, "value") else str(c.origen),
            metadata_=c.metadata_,
            cargado_por=c.cargado_por,
            importado_at=c.importado_at,
            created_at=c.created_at,
            updated_at=c.updated_at,
            aprobado=c.aprobado(),
        )
        for c in calificaciones
    ]


# ══════════════════════════════════════════════════════════════════════════════
# Create manual calificacion
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/manual", response_model=CalificacionResponse, status_code=status.HTTP_201_CREATED)
async def crear_calificacion_manual(
    body: CalificacionCreate,
    service: CalificacionService = Depends(_calificacion_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> CalificacionResponse:
    """Create a single manual calificacion."""
    calif = await service.crear_manual(
        entrada_padron_id=body.entrada_padron_id,
        materia_id=body.materia_id,
        actividad_nombre=body.actividad_nombre,
        nota=body.nota,
        es_numerica=body.es_numerica,
        carrera_id=body.carrera_id,
        cohorte_id=body.cohorte_id,
    )

    return CalificacionResponse(
        id=calif.id,
        tenant_id=calif.tenant_id,
        materia_id=calif.materia_id,
        carrera_id=calif.carrera_id,
        cohorte_id=calif.cohorte_id,
        entrada_padron_id=calif.entrada_padron_id,
        actividad_nombre=calif.actividad_nombre,
        nota=calif.nota,
        es_numerica=calif.es_numerica,
        origen=calif.origen.value if hasattr(calif.origen, "value") else str(calif.origen),
        metadata_=calif.metadata_,
        cargado_por=calif.cargado_por,
        importado_at=calif.importado_at,
        created_at=calif.created_at,
        updated_at=calif.updated_at,
        aprobado=calif.aprobado(),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Import: preview
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/importar/preview", response_model=ImportPreviewResponse)
async def preview_import(
    file: UploadFile,
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    service: ImportService = Depends(_import_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> ImportPreviewResponse:
    """Preview a calificaciones import file.

    Parses the XLSX, detects activity columns, and matches rows against
    the active padron version by email hash.
    """
    file_bytes = await file.read()
    return await service.preview(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        file_bytes=file_bytes,
        filename=file.filename or "archivo.xlsx",
    )


# ══════════════════════════════════════════════════════════════════════════════
# Import: confirm
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/importar/confirmar", response_model=ImportConfirmResponse)
async def confirm_import(
    file: UploadFile,
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    actividades_seleccionadas: list[str] = Query(
        ..., description="Activity column names to import",
    ),
    service: ImportService = Depends(_import_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> ImportConfirmResponse:
    """Confirm and persist a calificaciones import.

    Requires the same file to be re-uploaded (stateless design).
    The materia_id and cohorte_id are passed as query parameters since
    the body is ``multipart/form-data``.
    """
    file_bytes = await file.read()
    request = ImportConfirmRequest(
        materia_id=materia_id,
        cohorte_id=cohorte_id,
        actividades_seleccionadas=actividades_seleccionadas,
    )
    return await service.confirm(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        request=request,
        file_bytes=file_bytes,
        filename=file.filename or "archivo.xlsx",
    )


# ══════════════════════════════════════════════════════════════════════════════
# Finalización preview
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/importar-finalizacion/preview", response_model=PreviewFinalizacionResponse)
async def preview_finalizacion(
    file: UploadFile,
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    service: ImportService = Depends(_import_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> PreviewFinalizacionResponse:
    """Preview a finalización report.

    Cross-references a ``Finalizado`` column with grade columns to
    detect students marked as finished but without a grade.
    """
    file_bytes = await file.read()
    return await service.preview_finalizacion(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        file_bytes=file_bytes,
        filename=file.filename or "archivo.xlsx",
        current_user_id=service._current_user_id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Delete calificacion
# ══════════════════════════════════════════════════════════════════════════════


@router.delete("/{calificacion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_calificacion(
    calificacion_id: uuid.UUID,
    service: CalificacionService = Depends(_calificacion_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> None:
    """Soft-delete a calificacion."""
    deleted = await service.eliminar(calificacion_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Calificación no encontrada")


# ══════════════════════════════════════════════════════════════════════════════
# Umbral endpoints (mounted at /api/v1/umbrales)
# ══════════════════════════════════════════════════════════════════════════════

umbrales_router = APIRouter(prefix="/umbrales", tags=["umbrales"])


@umbrales_router.get("/{asignacion_id}", response_model=UmbralMateriaResponse)
async def obtener_umbral(
    asignacion_id: uuid.UUID,
    service: UmbralService = Depends(_umbral_service),
    _: None = Depends(require_permission("calificaciones:ver")),
) -> UmbralMateriaResponse:
    """Get the umbral configuration for a teaching assignment.

    Returns default values if no custom configuration exists.
    """
    umbral = await service.obtener_o_crear_default(asignacion_id=asignacion_id)
    return UmbralMateriaResponse(
        id=umbral.id,
        tenant_id=umbral.tenant_id,
        asignacion_id=umbral.asignacion_id,
        umbral_pct=umbral.umbral_pct,
        valores_aprobatorios=umbral.valores_aprobatorios,
        updated_by_id=umbral.updated_by_id,
        created_at=umbral.created_at,
        updated_at=umbral.updated_at,
    )


@umbrales_router.put("/{asignacion_id}", response_model=UmbralMateriaResponse)
async def actualizar_umbral(
    asignacion_id: uuid.UUID,
    body: UmbralMateriaUpdate,
    service: UmbralService = Depends(_umbral_service),
    _: None = Depends(require_permission("calificaciones:importar")),
) -> UmbralMateriaResponse:
    """Create or update the umbral configuration for an assignment."""
    umbral = await service.actualizar(
        asignacion_id=asignacion_id,
        umbral_pct=body.umbral_pct,
        valores_aprobatorios=body.valores_aprobatorios,
    )
    return UmbralMateriaResponse(
        id=umbral.id,
        tenant_id=umbral.tenant_id,
        asignacion_id=umbral.asignacion_id,
        umbral_pct=umbral.umbral_pct,
        valores_aprobatorios=umbral.valores_aprobatorios,
        updated_by_id=umbral.updated_by_id,
        created_at=umbral.created_at,
        updated_at=umbral.updated_at,
    )


__all__ = ["router", "umbrales_router"]
