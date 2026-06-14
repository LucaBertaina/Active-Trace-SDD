"""Router de encuentros — endpoints para gestión de slots e instancias.

Todos los endpoints requieren ``encuentros:gestionar``.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.encuentro import (
    InstanciaEncuentroResponse,
    InstanciaEncuentroUpdate,
    SlotConInstanciasResponse,
    SlotEncuentroCreate,
    SlotEncuentroResponse,
)
from app.services.encuentro_service import EncuentroService

router = APIRouter(prefix="/encuentros", tags=["encuentros"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> EncuentroService:
    return EncuentroService(db, tenant_id=current_user.tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# Slots
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/slots", response_model=SlotConInstanciasResponse, status_code=status.HTTP_201_CREATED)
async def crear_slot(
    data: SlotEncuentroCreate,
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Create a recurrent or unique encuentro slot.

    - Recurrent: set ``dia_semana``, ``fecha_inicio``, ``cant_semanas > 0``.
    - Unique: set ``fecha_unica``, ``cant_semanas = 0``.
    """
    try:
        if data.cant_semanas > 0:
            slot, instancias = await service.crear_slot_recurrente(
                data, actor_id=current_user.id,
            )
        elif data.fecha_unica is not None:
            slot, instancias = await service.crear_slot_unico(
                data, actor_id=current_user.id,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Must specify either cant_semanas > 0 (recurrent) or fecha_unica (unique)",
            )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return SlotConInstanciasResponse(
        slot=SlotEncuentroResponse.model_validate(slot),
        instancias=[InstanciaEncuentroResponse.model_validate(i) for i in instancias],
    )


@router.get("/slots", response_model=list[SlotEncuentroResponse])
async def listar_slots(
    materia_id: uuid.UUID = Query(..., description="Filter by materia"),
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
):
    """List all slots for a materia."""
    slots = await service.listar_slots_por_materia(materia_id)
    return [SlotEncuentroResponse.model_validate(s) for s in slots]


@router.get("/slots/{slot_id}", response_model=SlotConInstanciasResponse)
async def obtener_slot(
    slot_id: uuid.UUID,
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
):
    """Get a slot with its instances."""
    result = await service.obtener_slot_con_instancias(slot_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Slot not found",
        )
    slot, instancias = result
    return SlotConInstanciasResponse(
        slot=SlotEncuentroResponse.model_validate(slot),
        instancias=[InstanciaEncuentroResponse.model_validate(i) for i in instancias],
    )


@router.delete("/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_slot(
    slot_id: uuid.UUID,
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
):
    """Soft-delete a slot. Instances are preserved."""
    await service.eliminar_slot(slot_id)


# ══════════════════════════════════════════════════════════════════════════════
# Instancias
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/instancias", response_model=list[InstanciaEncuentroResponse])
async def listar_instancias(
    materia_id: uuid.UUID | None = Query(default=None, description="Filter by materia"),
    slot_id: uuid.UUID | None = Query(default=None, description="Filter by slot"),
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
):
    """List instances, optionally filtered by materia or slot."""
    if slot_id is not None:
        instancias = await service.listar_instancias_por_slot(slot_id)
    elif materia_id is not None:
        instancias = await service.listar_instancias_por_materia(materia_id)
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Either materia_id or slot_id is required",
        )
    return [InstanciaEncuentroResponse.model_validate(i) for i in instancias]


@router.get("/instancias/{instancia_id}", response_model=InstanciaEncuentroResponse)
async def obtener_instancia(
    instancia_id: uuid.UUID,
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
):
    """Get a single instance by id."""
    instancia = await service.obtener_instancia(instancia_id)
    if instancia is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Instance not found",
        )
    return InstanciaEncuentroResponse.model_validate(instancia)


@router.patch("/instancias/{instancia_id}", response_model=InstanciaEncuentroResponse)
async def actualizar_instancia(
    instancia_id: uuid.UUID,
    data: InstanciaEncuentroUpdate,
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Update an instance's state and/or metadata."""
    try:
        instancia = await service.actualizar_instancia(
            instancia_id, data, actor_id=current_user.id,
        )
    except HTTPException:
        raise
    return InstanciaEncuentroResponse.model_validate(instancia)


# ══════════════════════════════════════════════════════════════════════════════
# Export HTML
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/exportar-html", response_class=HTMLResponse)
async def exportar_html(
    materia_id: uuid.UUID = Query(..., description="Materia to export"),
    _: None = Depends(require_permission("encuentros:gestionar")),
    service: EncuentroService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Generate an HTML block with the encuentro calendar for a materia.

    Returns ``Content-Type: text/html`` for direct embedding in LMS.
    """
    html = await service.generar_bloque_html(
        materia_id=materia_id,
        actor_id=current_user.id,
    )
    return HTMLResponse(content=html, media_type="text/html")
