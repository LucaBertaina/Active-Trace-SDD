"""Calificacion file parser — XLSX grade import with activity detection.

Detects numeric columns (headers ending with ``(Real)``) vs textual columns,
ignores student identification headers, and produces sample rows for preview.

Usage::

    from app.services.calificacion_file_parser import (
        CalificacionFileParser,
        detect_actividades,
        parse_sample_rows,
    )

    result = CalificacionFileParser.parse_xlsx(file_bytes)
    actividades = detect_actividades(headers)
    sample = parse_sample_rows(rows, headers)
"""

from __future__ import annotations

import io
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Student identification columns to skip
SKIP_COLUMNS: set[str] = {"apellido", "nombre", "email", "legajo"}


def _normalise_header(raw: str) -> str:
    """Normalise a column header for comparison.

    Strips whitespace, lowercases, removes Spanish accents and common
    punctuation, and collapses internal whitespace/underscores.
    """
    result = raw.strip().lower()
    result = result.replace("í", "i").replace("ó", "o").replace("é", "e")
    result = result.replace("á", "a").replace("ú", "u").replace("ü", "u")
    result = result.replace("ñ", "n")
    result = re.sub(r"[\s_]+", "_", result)
    result = result.strip("._-")
    return result


def detect_actividades(headers: list[str]) -> list[dict[str, Any]]:
    """Detect activity columns from header names.

    Columns ending with ``(Real)`` are classified as ``"numerica"``.
    All other non-skip columns are classified as ``"textual"``.

    Args:
        headers: Raw header strings from the file.

    Returns:
        List of dicts with keys ``nombre`` (original header) and
        ``tipo`` (``"numerica"`` | ``"textual"``).
    """
    actividades: list[dict[str, Any]] = []
    for header in headers:
        normalised = _normalise_header(header)
        if normalised in SKIP_COLUMNS:
            continue

        stripped = header.strip()
        if "(Real)" in stripped:
            actividades.append({"nombre": stripped, "tipo": "numerica"})
        else:
            actividades.append({"nombre": stripped, "tipo": "textual"})
    return actividades


def parse_sample_rows(
    raw_rows: list[list[str]],
    headers: list[str],
    max_rows: int = 10,
) -> list[dict[str, Any]]:
    """Parse sample rows extracting identification and activity values.

    Args:
        raw_rows: Data rows (list of cell-value lists).
        headers: Header names corresponding to column indices.
        max_rows: Maximum number of rows to return.

    Returns:
        List of dicts with keys ``fila``, ``apellido``, ``nombre``,
        ``email``, and ``valores`` (a dict mapping activity name to value).
    """
    actividades = detect_actividades(headers)
    actividad_nombres = [a["nombre"] for a in actividades]

    # Map header names to column indices
    header_to_idx: dict[str, int] = {}
    for i, h in enumerate(headers):
        header_to_idx[h.strip()] = i

    result: list[dict[str, Any]] = []
    for row_idx, row in enumerate(raw_rows[:max_rows]):
        entry: dict[str, Any] = {"fila": row_idx + 1, "valores": {}}

        for col_name in ("Apellido", "Nombre", "Email"):
            idx = header_to_idx.get(col_name)
            if idx is not None and idx < len(row):
                entry[col_name.lower()] = (row[idx] or "").strip() or None

        for act_name in actividad_nombres:
            idx = header_to_idx.get(act_name)
            if idx is not None and idx < len(row):
                entry["valores"][act_name] = (row[idx] or "").strip()

        result.append(entry)
    return result


class CalificacionFileParser:
    """Parser for calificaciones XLSX files.

    Detects activity columns (numeric vs textual) and extracts sample
    rows with student information and grade values.
    """

    @staticmethod
    def parse_xlsx(file_bytes: bytes) -> dict[str, Any]:
        """Parse an XLSX file and return a structured result.

        Args:
            file_bytes: Raw file content as bytes.

        Returns:
            Dict with keys:
            - ``actividades``: list of detected activities (nombre + tipo)
            - ``columnas``: list of all header names
            - ``filas_muestra``: sample row dicts (up to 20)
            - ``total_filas``: total data rows in the file
        """
        import openpyxl

        wb = openpyxl.load_workbook(
            io.BytesIO(file_bytes), read_only=True, data_only=True,
        )
        ws = wb.active
        if ws is None:
            wb.close()
            raise ValueError("El archivo XLSX no tiene hojas activas")

        raw_rows: list[list[str]] = []
        for row in ws.iter_rows(values_only=True):
            raw_rows.append([str(c) if c is not None else "" for c in row])

        wb.close()

        if not raw_rows:
            return {
                "actividades": [],
                "columnas": [],
                "filas_muestra": [],
                "total_filas": 0,
            }

        # Locate header row (first non-empty row)
        header_row_idx = 0
        while header_row_idx < len(raw_rows) and not any(
            cell.strip() for cell in raw_rows[header_row_idx]
        ):
            header_row_idx += 1

        if header_row_idx >= len(raw_rows):
            return {
                "actividades": [],
                "columnas": [],
                "filas_muestra": [],
                "total_filas": 0,
            }

        headers = raw_rows[header_row_idx]
        data_rows = raw_rows[header_row_idx + 1 :]

        # Skip completely empty rows
        data_rows = [r for r in data_rows if any(cell.strip() for cell in r)]

        actividades = detect_actividades(headers)
        filas_muestra = parse_sample_rows(data_rows, headers, max_rows=20)

        return {
            "actividades": actividades,
            "columnas": [h.strip() for h in headers],
            "filas_muestra": filas_muestra,
            "total_filas": len(data_rows),
        }


__all__ = [
    "CalificacionFileParser",
    "detect_actividades",
    "parse_sample_rows",
]
