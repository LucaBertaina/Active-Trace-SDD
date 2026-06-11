"""ComunicacionService — business logic for communication dispatch.

Handles template substitution, email resolution, enqueue, approval,
cancellation, and lote tracking.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_value
from app.models.comunicacion import Comunicacion
from app.models.enums import EstadoComunicacion
from app.repositories.comunicacion_repository import ComunicacionRepository
from app.services.audit_service import (
    AUDIT_COMUNICACION_APROBAR,
    AUDIT_COMUNICACION_ENVIAR,
    AUDIT_COMUNICACION_RECHAZAR,
    audit,
)

_TEMPLATE_RE = re.compile(r"\{\{(\w+(?:\.\w+)*)\}\}")


def resolver_template(texto: str, template_vars: dict[str, str]) -> str:
    """Replace ``{{var}}`` placeholders with values from *template_vars*.

    If a variable is not found in ``template_vars``, the placeholder is
    left as-is (no replacement).

    Args:
        texto: Template text with ``{{placeholders}}``.
        template_vars: Dict mapping variable names to values.

    Returns:
        Text with placeholders substituted.
    """
    def _replacer(match: re.Match) -> str:
        var_name = match.group(1)
        return template_vars.get(var_name, match.group(0))
    return _TEMPLATE_RE.sub(_replacer, texto)


def ofuscar_email(email: str) -> str:
    """Partially hide an email for display (e.g. ``l***@example.com``).

    Args:
        email: Full email address.

    Returns:
        Ofuscated email with only the first character and domain visible.
    """
    if "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 1:
        return f"{local}***@{domain}"
    return f"{local[0]}***@{domain}"


class ComunicacionService:
    """Business logic for communication operations."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.session = session
        self.tenant_id = tenant_id
        self.repo = ComunicacionRepository(session, tenant_id=tenant_id)

    async def preview(
        self,
        asunto_template: str,
        cuerpo_template: str,
        destinatarios: Sequence[dict],
        materia_id: uuid.UUID | None = None,
    ) -> list[dict]:
        """Generate previews for a list of recipients.

        Each entry in *destinatarios* should have:
            - ``entrada_padron_id`` (UUID)
            - ``template_vars`` (optional dict)

        Args:
            asunto_template: Template for the subject line.
            cuerpo_template: Template for the body.
            destinatarios: List of recipient descriptors.
            materia_id: Optional materia context.

        Returns:
            List of preview dicts with ``entrada_padron_id``,
            ``destinatario`` (ofuscated), ``asunto``, ``cuerpo``.
        """
        previews = []
        for dest in destinatarios:
            vars = dict(dest.get("template_vars") or {})

            # Resolve from DB if not provided
            if "materia.nombre" not in vars and materia_id:
                vars["materia.nombre"] = str(materia_id)  # placeholder for now

            asunto = resolver_template(asunto_template, vars)
            cuerpo = resolver_template(cuerpo_template, vars)

            previews.append({
                "entrada_padron_id": dest.get("entrada_padron_id"),
                "destinatario": ofuscar_email(vars.get("email", "email@dominio.com")),
                "asunto": asunto,
                "cuerpo": cuerpo,
            })
        return previews

    async def enqueue(
        self,
        materia_id: uuid.UUID,
        entrada_padron_ids: list[uuid.UUID],
        asunto_template: str,
        cuerpo_template: str,
        template_vars_defaults: dict[str, str] | None,
        usuario_id: uuid.UUID,
        requiere_aprobacion: bool,
    ) -> dict:
        """Enqueue mass communications for a list of students.

        Args:
            materia_id: Subject context.
            entrada_padron_ids: List of EntradaPadron UUIDs.
            asunto_template: Subject template.
            cuerpo_template: Body template.
            template_vars_defaults: Default template variables.
            usuario_id: Who is sending.
            requiere_aprobacion: Whether this tenant requires approval.

        Returns:
            Dict with ``lote_id`` and ``cantidad``.
        """
        lote_id = uuid.uuid4()
        defaults = template_vars_defaults or {}
        now = datetime.now(timezone.utc)
        comunicaciones: list[Comunicacion] = []

        # Resolve each EntradaPadron
        from app.models.padron import EntradaPadron
        from app.repositories.entrada_padron_repository import EntradaPadronRepository

        ep_repo = EntradaPadronRepository(self.session, tenant_id=self.tenant_id)
        entradas = []
        for ep_id in entrada_padron_ids:
            ep = await ep_repo.get(ep_id)
            if ep is None:
                raise ValueError(f"EntradaPadron {ep_id} not found")
            entradas.append(ep)

        for ep in entradas:
            vars_dict = dict(defaults)
            vars_dict.setdefault("alumno.nombre", ep.nombre)
            vars_dict.setdefault("alumno.apellido", ep.apellidos)

            asunto = resolver_template(asunto_template, vars_dict)
            cuerpo = resolver_template(cuerpo_template, vars_dict)

            email = ep.email  # already encrypted in DB
            destinatario_encrypted = encrypt_value(email)

            c = Comunicacion(
                tenant_id=self.tenant_id,
                enviado_por=usuario_id,
                materia_id=materia_id,
                lote_id=lote_id,
                destinatario=destinatario_encrypted,
                asunto=asunto,
                cuerpo=cuerpo,
                estado=EstadoComunicacion.PENDIENTE,
                template_vars=vars_dict,
            )
            comunicaciones.append(c)

        await self.repo.create_many(comunicaciones)

        # Record audit
        await audit(
            db=self.session,
            accion=AUDIT_COMUNICACION_ENVIAR,
            actor_id=usuario_id,
            tenant_id=self.tenant_id,
            materia_id=materia_id,
            detalle={
                "lote_id": str(lote_id),
                "cantidad": len(comunicaciones),
                "materia_id": str(materia_id),
            },
            filas_afectadas=len(comunicaciones),
        )

        return {"lote_id": lote_id, "cantidad": len(comunicaciones)}

    async def aprobar_lote(
        self, lote_id: uuid.UUID, aprobador_id: uuid.UUID,
    ) -> int:
        """Approve all pending communications in a lote.

        Args:
            lote_id: The batch UUID.
            aprobador_id: UUID of the approving user.

        Returns:
            Number of records approved.
        """
        count = await self.repo.aprobar_lote(lote_id, aprobador_id)

        await audit(
            db=self.session,
            accion=AUDIT_COMUNICACION_APROBAR,
            actor_id=aprobador_id,
            tenant_id=self.tenant_id,
            detalle={"lote_id": str(lote_id), "aprobados": count},
            filas_afectadas=count,
        )
        return count

    async def rechazar_lote(
        self, lote_id: uuid.UUID, usuario_id: uuid.UUID,
    ) -> int:
        """Reject all pending communications in a lote.

        Args:
            lote_id: The batch UUID.
            usuario_id: UUID of the rejecting user.

        Returns:
            Number of records rejected.
        """
        count = await self.repo.rechazar_lote(lote_id)

        await audit(
            db=self.session,
            accion=AUDIT_COMUNICACION_RECHAZAR,
            actor_id=usuario_id,
            tenant_id=self.tenant_id,
            detalle={"lote_id": str(lote_id), "rechazados": count},
            filas_afectadas=count,
        )
        return count

    async def cancelar(
        self, comunicacion_id: uuid.UUID, usuario_id: uuid.UUID,
    ) -> Comunicacion:
        """Cancel an individual Pendiente communication.

        Args:
            comunicacion_id: UUID of the record.
            usuario_id: UUID of the user cancelling.

        Returns:
            The updated Comunicacion.

        Raises:
            ValueError: If not found or invalid state.
        """
        entity = await self.repo.cancelar(comunicacion_id, self.tenant_id)
        if entity is None:
            raise ValueError("Communication not found")

        await audit(
            db=self.session,
            accion=AUDIT_COMUNICACION_ENVIAR,
            actor_id=usuario_id,
            tenant_id=self.tenant_id,
            detalle={
                "comunicacion_id": str(comunicacion_id),
                "estado_previo": "Pendiente",
                "accion": "cancelado",
            },
        )
        return entity

    async def listar_lotes(self) -> list[dict]:
        """Get summary of all lotes for the tenant."""
        return await self.repo.get_lotes_summary(self.tenant_id)

    async def obtener_lote(self, lote_id: uuid.UUID) -> dict:
        """Get detail of a specific lote.

        Returns:
            Dict with lote stats and communications list.
        """
        from app.core.security import decrypt_value

        stats = await self.repo.count_by_lote(lote_id, self.tenant_id)
        comunicaciones = await self.repo.get_by_lote(lote_id, self.tenant_id)

        def _safe_ofuscar(encrypted: str) -> str:
            """Decrypt and ofuscate an encrypted email."""
            try:
                plain = decrypt_value(encrypted)
                return ofuscar_email(plain)
            except Exception:
                return "***@***"

        return {
            "lote_id": lote_id,
            **stats,
            "comunicaciones": [
                {
                    "id": c.id,
                    "destinatario": _safe_ofuscar(c.destinatario),
                    "asunto": c.asunto,
                    "estado": c.estado.value if hasattr(c.estado, "value") else str(c.estado),
                    "lote_id": c.lote_id,
                    "enviado_at": c.enviado_at,
                    "error_msg": c.error_msg,
                    "created_at": c.created_at,
                }
                for c in comunicaciones
            ],
        }
