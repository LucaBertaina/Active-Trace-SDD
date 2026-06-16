"""InboxService — business logic for internal messaging (inbox).

Handles listing threads, reading thread details, creating new threads,
and responding to existing threads. All operations verify participant
membership for security.
"""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hilo_mensaje import HiloMensaje
from app.models.mensaje import Mensaje
from app.models.user import User
from app.repositories.hilo_mensaje_repository import HiloMensajeRepository
from app.repositories.mensaje_repository import MensajeRepository
from app.repositories.user_repository import UserRepository
from app.schemas.inbox import (
    HiloCreate,
    HiloCreateResponse,
    HiloDetalle,
    HiloListResponse,
    HiloParticipanteInfo,
    MensajeCreate,
    MensajeCreateResponse,
    MensajeResponse,
    UltimoMensajeInfo,
)
from app.services.audit_service import AUDIT_MENSAJE_ENVIAR, audit


class InboxService:
    """Service for internal messaging operations.

    Usage::

        service = InboxService(session, tenant_id=tenant.id)
        hilos = await service.listar_hilos(user_id)
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._hilo_repo = HiloMensajeRepository(session, tenant_id=tenant_id)
        self._msg_repo = MensajeRepository(session, tenant_id=tenant_id)
        self._user_repo = UserRepository(session, tenant_id=tenant_id)
        self._session = session
        self._tenant_id = tenant_id

    async def _get_participante_info(self, participantes: list) -> list[HiloParticipanteInfo]:
        """Resolve participant UUIDs to user info."""
        info_list: list[HiloParticipanteInfo] = []
        for pid in participantes:
            user = await self._user_repo.find_by_id(pid)
            if user is not None:
                info_list.append(
                    HiloParticipanteInfo(
                        id=user.id,
                        nombre=user.nombre,
                        apellidos=user.apellidos,
                    )
                )
        return info_list

    async def _validate_participantes(self, participantes: list[uuid.UUID]) -> None:
        """Validate that all participant UUIDs correspond to existing users."""
        invalid: list[str] = []
        for pid in participantes:
            user = await self._user_repo.find_by_id(pid)
            if user is None:
                invalid.append(str(pid))
        if invalid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid participant(s): {', '.join(invalid)}",
            )

    async def listar_hilos(self, usuario_id: uuid.UUID) -> list[HiloListResponse]:
        """List all threads where the user is a participant.

        Returns thread summaries with last message info and unread counts.
        """
        hilos = await self._hilo_repo.list_by_participant(usuario_id)

        result: list[HiloListResponse] = []
        for hilo in hilos:
            # Get messages for this thread
            mensajes = await self._msg_repo.list_by_hilo(hilo.id)
            cant_mensajes = len(mensajes)
            no_leidos = await self._hilo_repo.count_no_leidos(hilo.id, usuario_id)

            ultimo: UltimoMensajeInfo | None = None
            if mensajes:
                last = mensajes[-1]
                remitente_nombre = ""
                if last.remitente:
                    remitente_nombre = (
                        f"{last.remitente.nombre} {last.remitente.apellidos}"
                    )
                preview = last.contenido[:100] if last.contenido else ""
                ultimo = UltimoMensajeInfo(
                    fecha=last.created_at,
                    remitente_id=last.remitente_id,
                    remitente_nombre=remitente_nombre,
                    contenido_preview=preview,
                )

            result.append(
                HiloListResponse(
                    id=hilo.id,
                    asunto=hilo.asunto,
                    cantidad_mensajes=cant_mensajes,
                    no_leidos=no_leidos,
                    ultimo_mensaje=ultimo,
                    updated_at=hilo.updated_at,
                )
            )

        return result

    async def obtener_hilo(
        self, hilo_id: uuid.UUID, usuario_id: uuid.UUID,
    ) -> HiloDetalle:
        """Get thread detail with messages, marking unread ones as read.

        Raises 404 if the thread does not exist.
        Raises 403 if the user is not a participant.
        """
        hilo = await self._hilo_repo.get_with_mensajes(hilo_id)
        if hilo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found",
            )

        # Check membership
        if usuario_id not in hilo.participantes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a participant in this thread",
            )

        # Mark messages from others as read
        await self._msg_repo.marcar_leidos(hilo_id, usuario_id)

        # Resolve participant info
        participantes = await self._get_participante_info(hilo.participantes)

        # Build message list
        mensajes_list: list[MensajeResponse] = []
        for m in (hilo.mensajes or []):
            mensajes_list.append(
                MensajeResponse(
                    id=m.id,
                    hilo_id=m.hilo_id,
                    remitente_id=m.remitente_id,
                    contenido=m.contenido,
                    leido_at=m.leido_at,
                    created_at=m.created_at,
                )
            )

        return HiloDetalle(
            id=hilo.id,
            asunto=hilo.asunto,
            participantes=participantes,
            mensajes=mensajes_list,
            created_at=hilo.created_at,
            updated_at=hilo.updated_at,
        )

    async def crear_hilo(
        self, usuario_id: uuid.UUID, data: HiloCreate,
    ) -> HiloCreateResponse:
        """Create a new thread with initial message.

        The authenticated user is automatically added to participants.
        Validates that all specified participants exist.
        Creates an audit log entry.

        Args:
            usuario_id: The authenticated user's UUID.
            data: Thread creation data (asunto, participantes, contenido).

        Returns:
            HiloCreateResponse with the new thread info.
        """
        # Build full participant list (include the sender)
        all_participants = list(set([usuario_id] + data.participantes))

        # Validate participants exist
        await self._validate_participantes(all_participants)

        # Create thread
        hilo = HiloMensaje(
            tenant_id=self._tenant_id,
            asunto=data.asunto,
            participantes=all_participants,
        )
        hilo = await self._hilo_repo.create(hilo)

        # Create initial message
        mensaje = Mensaje(
            tenant_id=self._tenant_id,
            hilo_id=hilo.id,
            remitente_id=usuario_id,
            contenido=data.contenido,
        )
        await self._msg_repo.create(mensaje)

        # Audit log
        await audit(
            accion=AUDIT_MENSAJE_ENVIAR,
            db=self._session,
            actor_id=usuario_id,
            tenant_id=self._tenant_id,
            detalle={
                "hilo_id": str(hilo.id),
                "asunto": data.asunto,
                "participantes": [str(p) for p in all_participants],
            },
        )

        return HiloCreateResponse(
            id=hilo.id,
            asunto=hilo.asunto,
            participantes=all_participants,
            created_at=hilo.created_at,
        )

    async def responder_hilo(
        self, hilo_id: uuid.UUID, usuario_id: uuid.UUID, data: MensajeCreate,
    ) -> MensajeCreateResponse:
        """Respond to an existing thread.

        Raises 404 if the thread does not exist.
        Raises 403 if the user is not a participant.
        Creates an audit log entry.

        Args:
            hilo_id: The thread UUID.
            usuario_id: The authenticated user's UUID.
            data: Response content.

        Returns:
            MensajeCreateResponse with the new message info.
        """
        hilo = await self._hilo_repo.get(hilo_id)
        if hilo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found",
            )

        # Check membership
        if usuario_id not in hilo.participantes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a participant in this thread",
            )

        mensaje = Mensaje(
            tenant_id=self._tenant_id,
            hilo_id=hilo_id,
            remitente_id=usuario_id,
            contenido=data.contenido,
        )
        mensaje = await self._msg_repo.create(mensaje)

        # Audit log
        await audit(
            accion=AUDIT_MENSAJE_ENVIAR,
            db=self._session,
            actor_id=usuario_id,
            tenant_id=self._tenant_id,
            detalle={
                "hilo_id": str(hilo_id),
                "mensaje_id": str(mensaje.id),
            },
        )

        return MensajeCreateResponse(
            id=mensaje.id,
            hilo_id=mensaje.hilo_id,
            remitente_id=mensaje.remitente_id,
            contenido=mensaje.contenido,
            leido_at=mensaje.leido_at,
            created_at=mensaje.created_at,
        )


__all__ = ["InboxService"]
