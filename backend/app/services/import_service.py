"""ImportService — two-phase grade import (preview → confirm).

Handles the full import workflow:
1. **Preview**: Parse the uploaded XLSX, detect activities, match rows
   against the active roster (``EntradaPadron``) via email hash, and
   return a preview with match/unmatch counts.
2. **Confirm**: Persist matched grade rows as ``Calificacion`` records
   in a single transaction and record an audit entry.
3. **Finalización preview**: Cross-reference a ``Finalizado`` column
   with grade columns to detect students who are marked finished but
   lack a grade.
"""

from __future__ import annotations

import io
import uuid
from typing import Any
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_email
from app.models.calificacion import Calificacion, OrigenCalificacion
from app.models.padron import EntradaPadron, VersionPadron
from app.repositories.calificacion_repository import CalificacionRepository
from app.schemas.calificacion import (
    ActividadDetectada,
    AdvertenciaImport,
    AlumnoSinCalificar,
    FilaPreviewCalificacion,
    ImportConfirmRequest,
    ImportConfirmResponse,
    ImportPreviewResponse,
    PreviewFinalizacionResponse,
)
from app.services.calificacion_file_parser import CalificacionFileParser, detect_actividades
from app.services.audit_service import AUDIT_CALIFICACIONES_IMPORTAR, audit

_STUDENT_COLUMNS = {"Apellido", "Nombre", "Email", "Legajo"}


class ImportService:
    """Two-phase grade import (preview → confirm).

    Args:
        session: Active SQLAlchemy async session.
        tenant_id: Tenant scope UUID.
        current_user_id: UUID of the authenticated user.
    """

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        current_user_id: uuid.UUID,
    ) -> None:
        self._session = session
        self._tenant_id = tenant_id
        self._current_user_id = current_user_id
        self._repo = CalificacionRepository(session, tenant_id=tenant_id)

    # ══════════════════════════════════════════════════════════════════════
    # Preview
    # ══════════════════════════════════════════════════════════════════════

    async def preview(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None,
        cohorte_id: uuid.UUID | None,
        file_bytes: bytes,
        filename: str,
    ) -> ImportPreviewResponse:
        """Preview a calificaciones import file.

        Parses the file, detects activities, matches rows against the
        active padron version by email hash, and returns a preview with
        match/unmatch statistics.

        Args:
            materia_id: Subject UUID.
            carrera_id: Optional career UUID.
            cohorte_id: Optional cohort UUID.
            file_bytes: Raw file content.
            filename: Original filename (unused, format detected from content).

        Returns:
            ``ImportPreviewResponse`` with activities, sample rows, and
            match statistics.
        """
        parse_result = CalificacionFileParser.parse_xlsx(file_bytes)
        actividades_raw = parse_result["actividades"]
        columnas = parse_result["columnas"]
        filas_muestra = parse_result["filas_muestra"]
        total_filas = parse_result["total_filas"]

        # Convert detected activities to schema
        actividades_detectadas = [
            ActividadDetectada(nombre=a["nombre"], tipo=a["tipo"])
            for a in actividades_raw
        ]

        # Match rows against active padron version
        hash_map = await self._build_email_hash_map(materia_id, cohorte_id)

        # Build preview rows
        filas_preview: list[FilaPreviewCalificacion] = []
        matched = 0
        unmatched = 0

        for row in filas_muestra:
            email = (row.get("email") or "").strip()
            email_hash = hash_email(email) if email else ""
            match = email_hash in hash_map if email_hash else False

            filas_preview.append(
                FilaPreviewCalificacion(
                    fila=row["fila"],
                    apellido=row.get("apellido"),
                    nombre=row.get("nombre"),
                    email=row.get("email"),
                    valores=row["valores"],
                )
            )

            if match:
                matched += 1
            else:
                unmatched += 1

        # Build warnings for unmatched rows
        advertencias: list[AdvertenciaImport] = []
        if unmatched > 0:
            unmatched_rows = [
                r["fila"]
                for r in filas_muestra
                if not self._row_has_match(r, hash_map)
            ]
            advertencias.append(
                AdvertenciaImport(
                    tipo="sin_match",
                    mensaje=f"{unmatched} alumnos no encontrados en el padrón activo",
                    filas=unmatched_rows if unmatched_rows else None,
                )
            )

        # Adjust total_match by extrapolating from sample to full file
        # For simplicity we report sample match counts; the real full
        # match will happen at confirm time.
        return ImportPreviewResponse(
            actividades_detectadas=actividades_detectadas,
            filas=filas_preview,
            total_filas=total_filas,
            total_match=matched,
            total_sin_match=unmatched,
            advertencias=advertencias,
        )

    # ══════════════════════════════════════════════════════════════════════
    # Confirm
    # ══════════════════════════════════════════════════════════════════════

    async def confirm(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None,
        cohorte_id: uuid.UUID | None,
        request: ImportConfirmRequest,
        file_bytes: bytes,
        filename: str,
    ) -> ImportConfirmResponse:
        """Confirm and persist a calificaciones import.

        Re-parses the file, matches every row against the active padron
        version, creates ``Calificacion`` records for each selected
        activity, and records an audit entry — all in one transaction.

        Args:
            materia_id: Subject UUID.
            carrera_id: Optional career UUID.
            cohorte_id: Optional cohort UUID.
            request: ``ImportConfirmRequest`` with selected activities.
            file_bytes: Raw file content.
            filename: Original filename.

        Returns:
            ``ImportConfirmResponse`` with import statistics.
        """
        selected = request.actividades_seleccionadas

        # Re-parse the full file
        parse_result = CalificacionFileParser.parse_xlsx(file_bytes)
        columnas = parse_result["columnas"]

        # Build header → index mapping
        header_to_idx: dict[str, int] = {}
        for i, h in enumerate(parse_result["columnas"]):
            header_to_idx[h] = i

        # Re-parse all rows from the file for full processing
        raw_rows = self._reread_xlsx(file_bytes)

        if not raw_rows:
            return ImportConfirmResponse(total_importadas=0, warnings=["Archivo vacío"])

        # Locate header
        header_row_idx = 0
        while header_row_idx < len(raw_rows) and not any(
            cell.strip() for cell in raw_rows[header_row_idx]
        ):
            header_row_idx += 1
        if header_row_idx >= len(raw_rows):
            return ImportConfirmResponse(total_importadas=0, warnings=["Sin encabezados"])

        headers = raw_rows[header_row_idx]
        data_rows = raw_rows[header_row_idx + 1 :]
        data_rows = [r for r in data_rows if any(cell.strip() for cell in r)]

        # Build header index map from actual headers
        hdr_idx: dict[str, int] = {}
        for i, h in enumerate(headers):
            hdr_idx[h.strip()] = i

        # Find email column index
        email_idx = None
        for possible in ("Email", "email", "E-mail", "Correo"):
            if possible in hdr_idx:
                email_idx = hdr_idx[possible]
                break

        if email_idx is None:
            return ImportConfirmResponse(
                total_importadas=0,
                warnings=["No se encontró columna Email en el archivo"],
            )

        # Build email hash map of active padron entries
        hash_map = await self._build_email_hash_map(materia_id, cohorte_id)

        # Process each row and create calificaciones
        calificaciones: list[Calificacion] = []
        total_importadas = 0
        total_saltadas = 0
        warnings: list[str] = []

        for row_idx, row in enumerate(data_rows):
            email = (row[email_idx] if email_idx < len(row) else "").strip()
            if not email:
                total_saltadas += 1
                continue

            email_hash_val = hash_email(email)
            entrada = hash_map.get(email_hash_val)
            if entrada is None:
                total_saltadas += 1
                continue

            for act_name in selected:
                col_idx = hdr_idx.get(act_name)
                if col_idx is None or col_idx >= len(row):
                    continue

                raw_nota = (row[col_idx] or "").strip()
                if not raw_nota:
                    continue

                # Detect if numeric
                es_numerica = "(Real)" in act_name

                calif = Calificacion(
                    tenant_id=self._tenant_id,
                    materia_id=materia_id,
                    carrera_id=carrera_id,
                    cohorte_id=cohorte_id,
                    entrada_padron_id=entrada.id,
                    actividad_nombre=act_name,
                    nota=raw_nota,
                    es_numerica=es_numerica,
                    origen=OrigenCalificacion.IMPORTADO,
                    cargado_por=self._current_user_id,
                    importado_at=datetime.now(timezone.utc),
                    metadata_={
                        "archivo": filename,
                        "fila": row_idx + 2,  # +2 for header + 0-index
                    },
                )
                calificaciones.append(calif)
                total_importadas += 1

        if not calificaciones:
            return ImportConfirmResponse(
                total_importadas=0,
                total_saltadas=total_saltadas,
                warnings=["No se pudieron importar calificaciones. Verifique que los emails coincidan con el padrón activo."],
            )

        # Bulk create
        await self._repo.bulk_create(calificaciones)

        # Audit
        await audit(
            db=self._session,
            accion=AUDIT_CALIFICACIONES_IMPORTAR,
            actor_id=self._current_user_id,
            tenant_id=self._tenant_id,
            detalle={
                "archivo": filename,
                "materia_id": str(materia_id),
                "cohorte_id": str(cohorte_id),
                "total_importadas": total_importadas,
                "total_saltadas": total_saltadas,
                "actividades": selected,
            },
            filas_afectadas=total_importadas,
            materia_id=materia_id,
        )

        if total_saltadas > 0:
            warnings.append(f"{total_saltadas} filas no se importaron (sin match o sin email)")

        return ImportConfirmResponse(
            total_importadas=total_importadas,
            total_saltadas=total_saltadas,
            warnings=warnings,
        )

    # ══════════════════════════════════════════════════════════════════════
    # Finalización preview
    # ══════════════════════════════════════════════════════════════════════

    async def preview_finalizacion(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None,
        cohorte_id: uuid.UUID | None,
        file_bytes: bytes,
        filename: str,
        current_user_id: uuid.UUID,
    ) -> PreviewFinalizacionResponse:
        """Preview a finalización report.

        Scans the file for a ``Finalizado`` column and cross-references
        it with grade columns (``Calificación``, ``Nota final``) to
        identify students marked as finished but without a grade.

        Args:
            materia_id: Subject UUID.
            carrera_id: Optional career UUID.
            cohorte_id: Optional cohort UUID.
            file_bytes: Raw file content.
            filename: Original filename.
            current_user_id: Authenticated user UUID.

        Returns:
            ``PreviewFinalizacionResponse`` listing students without
            grades.
        """
        raw_rows = self._reread_xlsx(file_bytes)
        if not raw_rows:
            return PreviewFinalizacionResponse(
                alumnos_sin_calificar=[], total_sin_calificar=0, total_alumnos=0,
            )

        header_row_idx = 0
        while header_row_idx < len(raw_rows) and not any(
            cell.strip() for cell in raw_rows[header_row_idx]
        ):
            header_row_idx += 1
        if header_row_idx >= len(raw_rows):
            return PreviewFinalizacionResponse(
                alumnos_sin_calificar=[], total_sin_calificar=0, total_alumnos=0,
            )

        headers = raw_rows[header_row_idx]
        data_rows = raw_rows[header_row_idx + 1 :]
        data_rows = [r for r in data_rows if any(cell.strip() for cell in r)]

        hdr_idx: dict[str, int] = {}
        for i, h in enumerate(headers):
            hdr_idx[h.strip()] = i

        # Detect relevant columns
        finalizado_idx = None
        for possible in ("Finalizado", "finalizado", "FINALIZADO"):
            if possible in hdr_idx:
                finalizado_idx = hdr_idx[possible]
                break

        nota_col_names = ("Calificación", "Nota final", "calificacion", "nota_final")
        nota_idx = None
        for col_name in nota_col_names:
            if col_name in hdr_idx:
                nota_idx = hdr_idx[col_name]
                break

        nombre_idx = hdr_idx.get("Nombre")
        apellido_idx = hdr_idx.get("Apellido")

        alumnos_sin: list[AlumnoSinCalificar] = []
        total_alumnos = 0

        for row in data_rows:
            total_alumnos += 1

            # Check if finalized
            if finalizado_idx is not None:
                finalizado_val = (row[finalizado_idx] if finalizado_idx < len(row) else "").strip().lower()
                es_finalizado = finalizado_val in ("si", "sí", "yes", "1", "true", "x")
            else:
                es_finalizado = False

            if not es_finalizado:
                continue

            # Check if has a grade
            if nota_idx is not None:
                nota_val = (row[nota_idx] if nota_idx < len(row) else "").strip()
                if nota_val:
                    continue  # Has a grade, skip

            # Build student name
            alumno_nombre_parts = []
            if apellido_idx is not None and apellido_idx < len(row):
                alumno_nombre_parts.append(row[apellido_idx].strip())
            if nombre_idx is not None and nombre_idx < len(row):
                alumno_nombre_parts.append(row[nombre_idx].strip())

            full_name = " ".join(alumno_nombre_parts) if alumno_nombre_parts else f"Fila {total_alumnos + 1}"

            fecha = ""
            if finalizado_idx is not None and finalizado_idx < len(row):
                fecha = row[finalizado_idx].strip()

            alumnos_sin.append(
                AlumnoSinCalificar(
                    alumno_nombre=full_name,
                    actividad="Final",
                    fecha_finalizacion=fecha,
                ),
            )

        return PreviewFinalizacionResponse(
            alumnos_sin_calificar=alumnos_sin,
            total_sin_calificar=len(alumnos_sin),
            total_alumnos=total_alumnos,
        )

    # ══════════════════════════════════════════════════════════════════════
    # Internal helpers
    # ══════════════════════════════════════════════════════════════════════

    async def _build_email_hash_map(
        self,
        materia_id: uuid.UUID,
        cohorte_id: uuid.UUID | None,
    ) -> dict[str, EntradaPadron]:
        """Build a dict of email_hash → EntradaPadron for the active version.

        Args:
            materia_id: Subject UUID.
            cohorte_id: Optional cohort UUID.

        Returns:
            Dict mapping ``email_hash`` to ``EntradaPadron``.
        """
        stmt_version = select(VersionPadron).where(
            VersionPadron.tenant_id == self._tenant_id,
            VersionPadron.materia_id == materia_id,
            VersionPadron.deleted_at.is_(None),
            VersionPadron.activa == True,
        )
        if cohorte_id:
            stmt_version = stmt_version.where(
                VersionPadron.cohorte_id == cohorte_id,
            )

        result = await self._session.execute(stmt_version)
        version = result.unique().scalar_one_or_none()

        if not version:
            return {}

        stmt_entradas = select(EntradaPadron).where(
            EntradaPadron.version_id == version.id,
            EntradaPadron.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt_entradas)
        entradas = list(result.unique().scalars().all())

        return {e.email_hash: e for e in entradas}

    def _row_has_match(
        self,
        row: dict[str, Any],
        hash_map: dict[str, EntradaPadron],
    ) -> bool:
        """Check if a parsed row has a matching padron entry."""
        email = (row.get("email") or "").strip()
        if not email:
            return False
        return hash_email(email) in hash_map

    @staticmethod
    def _reread_xlsx(file_bytes: bytes) -> list[list[str]]:
        """Re-read an XLSX file and return all rows as string lists."""
        import openpyxl

        wb = openpyxl.load_workbook(
            io.BytesIO(file_bytes), read_only=True, data_only=True,
        )
        ws = wb.active
        if ws is None:
            wb.close()
            return []

        rows: list[list[str]] = []
        for row in ws.iter_rows(values_only=True):
            rows.append([str(c) if c is not None else "" for c in row])

        wb.close()
        return rows


__all__ = ["ImportService"]
