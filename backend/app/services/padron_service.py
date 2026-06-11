"""Padron service — business logic for roster import, preview, and versioning.

Provides the ``PadronService`` class that orchestrates the two-step
import flow (preview / confirm), version management (list, activate,
vaciar), and the Moodle sync.

All methods expect an authenticated ``Request`` with ``tenant_id`` and
``current_user`` already resolved by the router layer.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from fastapi import HTTPException, Request
from sqlalchemy import select

from app.models.padron import EntradaPadron, VersionPadron
from app.models.user import User
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.version_padron_repository import VersionPadronRepository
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
    VersionPadronOut,
)
from app.services.padron_file_parser import FileParseResult, FilaPadron, parse_padron_file
from app.core.security import hash_email, encrypt_value
from app.services.audit_service import registrar_audit, AUDIT_PADRON_CARGAR

logger = logging.getLogger(__name__)


class PadronService:
    """Service for all padron-related operations.

    Args:
        version_repo: Repository for ``VersionPadron``.
        entrada_repo: Repository for ``EntradaPadron``.
        request: FastAPI ``Request`` (used to extract tenant & user).
    """

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    MAX_ROWS = 10_000
    BATCH_SIZE = 500

    def __init__(
        self,
        version_repo: VersionPadronRepository,
        entrada_repo: EntradaPadronRepository,
        request: Request,
    ) -> None:
        self._version_repo = version_repo
        self._entrada_repo = entrada_repo
        self._request = request
        self._tenant_id: UUID = request.state.tenant_id
        self._current_user_id: UUID = request.state.current_user["id"]

    def _get_session(self):
        return self._request.state.db_session

    async def _check_materia_scope(self, materia_id: UUID) -> None:
        """Verify the current user can access this materia.

        PROFESOR can only access materias they are assigned to.
        COORDINADOR/ADMIN can access any materia in the tenant.

        Raises:
            HTTPException(403): If the user cannot access the materia.
        """
        from app.repositories.asignacion_repository import AsignacionRepository
        from app.services.permiso_service import resolve_effective_permissions

        session = self._get_session()
        permissions = await resolve_effective_permissions(
            session, [], user_id=self._current_user_id, request=self._request
        )

        # COORDINADOR/ADMIN have global scope (alcance=*)
        has_global_scope = any(
            p.endswith(":*") or p == "admin:todo"
            for p in permissions
        )
        if has_global_scope:
            return

        asignacion_repo = AsignacionRepository(session)
        asignaciones = await asignacion_repo.get_many_with_filters(
            usuario_id=self._current_user_id,
            materia_id=materia_id,
            vigente=True,
        )
        if not asignaciones:
            raise HTTPException(
                status_code=403,
                detail="No tienes acceso a esta materia",
            )

    async def _match_email_to_user(
        self, session, email_hash: str
    ) -> UUID | None:
        """Try to find a ``Usuario`` with the given email hash.

        Returns the user's UUID or ``None``.
        """
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(session, tenant_id=self._tenant_id)
        # We pass a dummy email since find_by_email will hash it internally.
        # But we already have the hash, so we query directly instead.
        stmt = select(User).where(
            User.tenant_id == self._tenant_id,
            User.email_hash == email_hash,
            User.deleted_at.is_(None),
        )
        result = await session.execute(stmt)
        user = result.unique().scalar_one_or_none()
        return user.id if user else None

    @staticmethod
    def _parse_result_to_filas_preview(
        parse_result: FileParseResult, max_rows: int = 20
    ) -> list[FilaPreview]:
        """Convert raw parsed rows to ``FilaPreview`` objects."""
        preview: list[FilaPreview] = []
        for fila in parse_result.filas[:max_rows]:
            preview.append(
                FilaPreview(
                    fila=fila.fila_num,
                    nombre=fila.nombre,
                    apellidos=fila.apellido,
                    email=fila.email,
                    comision=None,
                    regional=None,
                )
            )
        return preview

    @staticmethod
    def _parse_result_to_advertencias(
        parse_result: FileParseResult,
    ) -> list[AdvertenciaImport]:
        """Convert parsing errors to ``AdvertenciaImport`` objects."""
        advertencias: list[AdvertenciaImport] = []
        for error in parse_result.errores:
            advertencias.append(
                AdvertenciaImport(
                    tipo="email_invalido" if "email" in error.mensaje.lower() else "sin_nombre",
                    mensaje=error.mensaje,
                    filas=[error.fila_num],
                )
            )
        return advertencias

    # ── Preview ─────────────────────────────────────────────────────────

    async def preview_file(
        self,
        file_bytes: bytes,
        filename: str,
    ) -> ImportPreviewResponse:
        """Parse and preview a roster file.

        Args:
            file_bytes: Raw file content.
            filename: Original filename (for format detection).

        Returns:
            ``ImportPreviewResponse`` with parsed rows, stats, and
            warnings.

        Raises:
            HTTPException(400): If the file is too large or has too
                many rows.
        """
        if len(file_bytes) > self.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"Archivo demasiado grande. Máximo {self.MAX_FILE_SIZE // (1024 * 1024)} MB",
            )

        parse_result = await parse_padron_file(file_bytes, filename, preview_rows=20)

        if parse_result.total_filas > self.MAX_ROWS:
            raise HTTPException(
                status_code=400,
                detail=f"Demasiadas filas. Máximo {self.MAX_ROWS}",
            )

        columnas_detectadas: list[str] = []
        if parse_result.filas:
            columnas_detectadas = ["nombre", "apellido", "email"]
            if parse_result.filas[0].dni:
                columnas_detectadas.append("dni")

        filas = self._parse_result_to_filas_preview(parse_result, max_rows=20)
        advertencias = self._parse_result_to_advertencias(parse_result)
        valido = len(parse_result.errores) == 0 and parse_result.total_filas > 0

        return ImportPreviewResponse(
            columnas_detectadas=columnas_detectadas,
            filas=filas,
            total_filas=parse_result.total_filas,
            advertencias=advertencias,
            valido=valido,
        )

    # ── Confirm import ──────────────────────────────────────────────────

    async def confirm_import(
        self,
        data: ImportConfirmRequest,
        file_bytes: bytes,
        filename: str,
    ) -> ImportConfirmResponse:
        """Confirm an import after preview.

        Re-parses the file, creates a new ``VersionPadron``, bulk-inserts
        ``EntradaPadron`` entries, and deactivates the previous version.

        Args:
            data: The ``ImportConfirmRequest`` with materia_id,
                cohorte_id.
            file_bytes: Raw file content (re-parsed).
            filename: Original filename.

        Returns:
            ``ImportConfirmResponse`` with import results.
        """
        await self._check_materia_scope(data.materia_id)

        session = self._get_session()

        # Re-parse the file
        parse_result = await parse_padron_file(file_bytes, filename, preview_rows=0)

        if not parse_result.filas:
            raise HTTPException(
                status_code=400,
                detail="No hay filas válidas para importar",
            )

        # Detect email duplicates within the import
        emails_vistos: set[str] = set()
        filas_duplicadas: list[int] = []
        for fila in parse_result.filas:
            key = fila.email.lower().strip()
            if key in emails_vistos:
                filas_duplicadas.append(fila.fila_num)
            emails_vistos.add(key)

        # Create the version (activa=True)
        version = VersionPadron(
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            activa=True,
            cargado_por=self._current_user_id,
            tenant_id=self._tenant_id,
        )
        session.add(version)
        await session.flush()

        # Deactivate other versions for same (materia, cohorte)
        other_versions = await self._version_repo.get_active_by_materia(
            data.materia_id, data.cohorte_id
        )
        for ov in other_versions:
            if ov.id != version.id:
                ov.activa = False

        # Bulk insert entries in batches
        total_importadas = 0
        for i in range(0, len(parse_result.filas), self.BATCH_SIZE):
            batch = parse_result.filas[i : i + self.BATCH_SIZE]
            for fila in batch:
                email_hash_value = hash_email(fila.email)
                encrypted = encrypt_value(fila.email)
                usuario_id = await self._match_email_to_user(
                    session, email_hash_value
                )
                entrada = EntradaPadron(
                    version_id=version.id,
                    legajo=fila.legajo,
                    apellidos=fila.apellido,
                    nombre=fila.nombre,
                    email=encrypted,
                    email_hash=email_hash_value,
                    dni=fila.dni,
                    usuario_id=usuario_id,
                    tenant_id=self._tenant_id,
                )
                session.add(entrada)
                total_importadas += 1

        await session.flush()

        # Build advertencias for duplicates
        advertencias: list[AdvertenciaImport] = []
        if filas_duplicadas:
            advertencias.append(
                AdvertenciaImport(
                    tipo="duplicado",
                    mensaje=f"Se encontraron {len(filas_duplicadas)} filas con email duplicado",
                    filas=filas_duplicadas,
                )
            )

        # Audit
        await registrar_audit(
            session=session,
            accion=AUDIT_PADRON_CARGAR,
            actor_id=self._current_user_id,
            tenant_id=self._tenant_id,
            request=self._request,
            detalle={
                "tipo": "import",
                "materia_id": str(data.materia_id),
                "cohorte_id": str(data.cohorte_id),
                "version_id": str(version.id),
                "total_filas": total_importadas,
                "duplicados": len(filas_duplicadas),
                "fuente": "archivo",
            },
        )

        return ImportConfirmResponse(
            version_id=version.id,
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            total_entradas=total_importadas,
            activa=True,
            advertencias=advertencias,
        )

    # ── Version listing ─────────────────────────────────────────────────

    async def list_versions(
        self,
        materia_id: UUID,
        cohorte_id: UUID | None = None,
    ) -> list[VersionPadronOut]:
        """List all versions for a (materia, cohorte).

        Args:
            materia_id: Filter by materia.
            cohorte_id: Optional filter by cohorte.

        Returns:
            List of ``VersionPadronOut``.
        """
        await self._check_materia_scope(materia_id)

        versions = await self._version_repo.get_by_materia(materia_id, cohorte_id)

        result: list[VersionPadronOut] = []
        for v in versions:
            entry_count = await self._entrada_repo.count_by_version(v.id)
            result.append(
                VersionPadronOut(
                    id=v.id,
                    materia_id=v.materia_id,
                    cohorte_id=v.cohorte_id,
                    activa=v.activa,
                    cargado_por=v.cargado_por,
                    cargado_at=v.created_at,
                    created_at=v.created_at,
                    total_entradas=entry_count,
                )
            )
        return result

    async def get_version_detail(
        self,
        version_id: UUID,
        page: int = 1,
        page_size: int = 50,
    ) -> VersionDetalleOut:
        """Get a version with its paginated entries.

        Args:
            version_id: Version UUID.
            page: Page number (1-indexed).
            page_size: Items per page.

        Returns:
            ``VersionDetalleOut`` with version metadata and entries.
        """
        session = self._get_session()
        version = await self._version_repo.get_by_id(version_id)
        if not version:
            raise HTTPException(status_code=404, detail="Versión no encontrada")

        await self._check_materia_scope(version.materia_id)

        entries, total = await self._entrada_repo.get_by_version(
            version_id, page=page, page_size=page_size
        )

        entries_out: list[EntradaPadronOut] = []
        for e in entries:
            entries_out.append(
                EntradaPadronOut(
                    id=e.id,
                    version_id=e.version_id,
                    usuario_id=e.usuario_id,
                    legajo=e.legajo,
                    nombre=e.nombre,
                    apellidos=e.apellidos,
                    email=e.email,
                    email_hash=e.email_hash,
                    dni=e.dni,
                    regional=None,
                )
            )

        return VersionDetalleOut(
            id=version.id,
            materia_id=version.materia_id,
            cohorte_id=version.cohorte_id,
            activa=version.activa,
            cargado_por=version.cargado_por,
            cargado_at=version.created_at,
            created_at=version.created_at,
            entries=entries_out,
            total_entries=total,
            page=page,
            page_size=page_size,
        )

    async def activate_version(self, version_id: UUID) -> VersionPadronOut:
        """Activate a specific version, deactivating others.

        Args:
            version_id: Version UUID to activate.

        Returns:
            The activated ``VersionPadronOut``.
        """
        session = self._get_session()
        version = await self._version_repo.get_by_id(version_id)
        if not version:
            raise HTTPException(status_code=404, detail="Versión no encontrada")

        await self._check_materia_scope(version.materia_id)

        # Deactivate other versions for same (materia, cohorte)
        other = await self._version_repo.get_active_by_materia(
            version.materia_id, version.cohorte_id
        )
        for ov in other:
            if ov.id != version_id:
                ov.activa = False

        version.activa = True
        await session.flush()

        entry_count = await self._entrada_repo.count_by_version(version_id)

        await registrar_audit(
            session=session,
            accion=AUDIT_PADRON_CARGAR,
            actor_id=self._current_user_id,
            tenant_id=self._tenant_id,
            request=self._request,
            detalle={
                "tipo": "activar_version",
                "version_id": str(version_id),
                "materia_id": str(version.materia_id),
            },
        )

        return VersionPadronOut(
            id=version.id,
            materia_id=version.materia_id,
            cohorte_id=version.cohorte_id,
            activa=version.activa,
            cargado_por=version.cargado_por,
            cargado_at=version.created_at,
            created_at=version.created_at,
            total_entradas=entry_count,
        )

    # ── Vaciar materia ──────────────────────────────────────────────────

    async def vaciar_materia(
        self,
        materia_id: UUID,
        confirm: bool = False,
    ) -> VaciarResponse:
        """Soft-delete all versions for a materia.

        PROFESOR can only vacate their own versions.
        COORDINADOR/ADMIN can vacate any version.

        Args:
            materia_id: Materia UUID to vacate.
            confirm: Must be ``True`` to execute.

        Raises:
            HTTPException(400): If ``confirm`` is not ``True``.
        """
        if not confirm:
            raise HTTPException(
                status_code=400,
                detail="Debe confirmar la operación con ?confirm=true",
            )

        await self._check_materia_scope(materia_id)

        session = self._get_session()

        versions = await self._version_repo.get_by_materia(materia_id)

        from app.services.permiso_service import resolve_effective_permissions

        permissions = await resolve_effective_permissions(
            session, [], user_id=self._current_user_id, request=self._request
        )
        has_global_scope = any(
            p.endswith(":*") or p == "admin:todo"
            for p in permissions
        )

        if not has_global_scope:
            versions = [v for v in versions if v.cargado_por == self._current_user_id]

        if not versions:
            return VaciarResponse(
                versiones_afectadas=0,
                entradas_afectadas=0,
                materia_id=materia_id,
            )

        versiones_afectadas = len(versions)
        entradas_afectadas = 0

        for version in versions:
            count = await self._entrada_repo.count_by_version(version.id)
            entradas_afectadas += count
            await self._version_repo.soft_delete(version.id)

        await session.flush()

        await registrar_audit(
            db=session,
            accion=AUDIT_PADRON_CARGAR,
            actor_id=self._current_user_id,
            tenant_id=self._tenant_id,
            filas_afectadas=versiones_afectadas,
            detalle={
                "tipo": "vaciar",
                "materia_id": str(materia_id),
                "versiones_afectadas": versiones_afectadas,
                "entradas_afectadas": entradas_afectadas,
            },
        )

        return VaciarResponse(
            versiones_afectadas=versiones_afectadas,
            entradas_afectadas=entradas_afectadas,
            materia_id=materia_id,
        )

    # ── Moodle sync ─────────────────────────────────────────────────────

    async def sync_from_moodle(
        self,
        data: SyncMoodleRequest,
    ) -> SyncMoodleResponse:
        """Sync roster from Moodle for a given materia.

        Creates a new version from Moodle WS enrolled users.

        Args:
            data: ``SyncMoodleRequest`` with materia_id and cohorte_id.

        Returns:
            ``SyncMoodleResponse`` with sync results.

        Raises:
            HTTPException(502): If Moodle WS fails.
            HTTPException(400): If Moodle is not configured.
        """
        await self._check_materia_scope(data.materia_id)

        session = self._get_session()

        # Resolve Moodle course ID from materia configuration
        moodle_course_id = await self._resolve_moodle_course_id(data.materia_id)
        if moodle_course_id is None:
            raise HTTPException(
                status_code=400,
                detail="Esta materia no tiene un curso Moodle configurado. "
                       "Use la importación manual por archivo.",
            )

        from app.integrations.moodle_ws import (
            MoodleClient,
            MoodleWSConfigError,
            MoodleWSFault,
            MoodleWSRetry,
        )

        try:
            client = MoodleClient(str(self._tenant_id))
            moodle_users = await client.get_enrolled_users(moodle_course_id)
        except MoodleWSConfigError as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Moodle no configurado: {exc}",
            )
        except (MoodleWSFault, MoodleWSRetry) as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Error al conectar con Moodle: {exc}",
            )

        if not moodle_users:
            raise HTTPException(
                status_code=400,
                detail="No se encontraron usuarios en el curso de Moodle",
            )

        # Create a new version
        version = VersionPadron(
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            activa=True,
            cargado_por=self._current_user_id,
            tenant_id=self._tenant_id,
        )
        session.add(version)
        await session.flush()

        total_importadas = 0
        for mu in moodle_users:
            email = (mu.get("email") or "").strip()
            fullname = (mu.get("fullname") or "").strip()
            moodle_id = mu.get("id")

            if not email:
                continue

            # Extract nombre/apellido from fullname
            parts = fullname.split(" ", 1)
            apellido = parts[0] if parts else ""
            nombre = parts[1] if len(parts) > 1 else ""

            if not apellido:
                apellido = mu.get("lastname", "")
            if not nombre:
                nombre = mu.get("firstname", "")
            if not apellido and not nombre:
                nombre = email.split("@")[0]
                apellido = "."

            email_hash_value = hash_email(email)
            encrypted = encrypt_value(email)
            usuario_id = await self._match_email_to_user(
                session, email_hash_value
            )

            entrada = EntradaPadron(
                version_id=version.id,
                legajo=str(moodle_id),
                apellidos=apellido,
                nombre=nombre,
                email=encrypted,
                email_hash=email_hash_value,
                dni=None,
                usuario_id=usuario_id,
                tenant_id=self._tenant_id,
            )
            session.add(entrada)
            total_importadas += 1

        await session.flush()

        # Deactivate previous version
        other = await self._version_repo.get_active_by_materia(
            data.materia_id, data.cohorte_id
        )
        for ov in other:
            if ov.id != version.id:
                ov.activa = False

        await session.flush()

        # Audit
        await registrar_audit(
            session=session,
            accion=AUDIT_PADRON_CARGAR,
            actor_id=self._current_user_id,
            tenant_id=self._tenant_id,
            request=self._request,
            detalle={
                "tipo": "moodle_sync",
                "materia_id": str(data.materia_id),
                "cohorte_id": str(data.cohorte_id),
                "version_id": str(version.id),
                "total_sincronizadas": total_importadas,
                "fuente": "moodle",
            },
        )

        return SyncMoodleResponse(
            version_id=version.id,
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            total_entradas=total_importadas,
            origen="moodle_sync",
        )

    async def _resolve_moodle_course_id(self, materia_id: UUID) -> int | None:
        """Resolve the Moodle course ID from a materia's configuration."""
        from app.repositories.materia_repository import MateriaRepository

        session = self._get_session()
        materia_repo = MateriaRepository(session)
        materia = await materia_repo.get_by_id(materia_id)
        if not materia:
            raise HTTPException(status_code=404, detail="Materia no encontrada")
        moodle_id = getattr(materia, "moodle_course_id", None)
        return int(moodle_id) if moodle_id is not None else None
