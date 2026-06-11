"""Padron file parser — XLSX/CSV roster import with preview and validation.

Detects file format, parses student rows, validates column mapping, and
produces a preview with parsing errors before confirmation.

Usage::

    from app.services.padron_file_parser import parse_padron_file, FileParseResult

    # Preview stage (returns first N rows)
    result = await parse_padron_file(file_bytes, filename, materia_id)

    # If confirmed, use create_entradas to bulk-insert
    from app.services.padron_service import PadronService
    ...

Supported formats:

    - ``.xlsx`` — Microsoft Excel (via ``openpyxl``)
    - ``.xls`` — Legacy Excel (via ``openpyxl`` with ``read_only=True``)
    - ``.csv`` — Comma-separated values (via stdlib ``csv``)
"""

from __future__ import annotations

import csv
import io
import logging
import re
from dataclasses import dataclass, field
from typing import IO, BinaryIO
from uuid import UUID

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# Data types
# ══════════════════════════════════════════════════════════════════════════════


@dataclass
class FilaPadron:
    """A single parsed row from the roster file.

    Attributes:
        legajo: Student ID number (``matrícula``).
        apellido: Student surname.
        nombre: Student given name(s).
        email: Student email address.
        dni: Optional national ID number.
        fila_num: 1-based row number in the original file (for error
            reporting).
    """
    legajo: str
    apellido: str
    nombre: str
    email: str
    dni: str | None = None
    fila_num: int = 0


@dataclass
class ErrorParseo:
    """A parsing error for a single row.

    Attributes:
        fila_num: 1-based row number where the error occurred.
        mensaje: Human-readable error description.
    """
    fila_num: int
    mensaje: str


@dataclass
class FileParseResult:
    """Result of parsing a roster file.

    Attributes:
        filas: List of successfully parsed rows.
        errores: List of per-row parsing errors.
        total_filas: Total rows processed (including errors).
        formato: Detected file format (``xlsx``, ``csv``).
        nombre_archivo: Original filename.
    """
    filas: list[FilaPadron] = field(default_factory=list)
    errores: list[ErrorParseo] = field(default_factory=list)
    total_filas: int = 0
    formato: str = ""
    nombre_archivo: str = ""


# ══════════════════════════════════════════════════════════════════════════════
# Column mapping
# ══════════════════════════════════════════════════════════════════════════════

# Normalised column-name → internal field mapping
_COLUMN_ALIASES: dict[str, str] = {
    "legajo": "legajo",
    "matricula": "legajo",
    "matrícula": "legajo",
    "nro_legajo": "legajo",
    "numero_legajo": "legajo",
    "número_legajo": "legajo",
    "apellido": "apellido",
    "apellidos": "apellido",
    "nombre": "nombre",
    "nombres": "nombre",
    "name": "nombre",
    "first_name": "nombre",
    "email": "email",
    "e-mail": "email",
    "mail": "email",
    "correo": "email",
    "correo_electronico": "email",
    "correo_electrónico": "email",
    "dni": "dni",
    "documento": "dni",
    "documento_identidad": "dni",
    "nro_documento": "dni",
    "nro_dni": "dni",
    "cuit": "dni",
}

_REQUIRED_FIELDS = {"legajo", "apellido", "nombre", "email"}


def _normalise_header(raw: str) -> str:
    """Normalise a column header to lowercase, strip, remove accents."""
    result = raw.strip().lower()
    # Basic accent removal (Spanish)
    result = result.replace("í", "i").replace("ó", "o").replace("é", "e")
    result = result.replace("á", "a").replace("ú", "u").replace("ü", "u")
    result = result.replace("ñ", "n")
    # Remove spaces/underscores
    result = re.sub(r"[\s_]+", "_", result)
    # Remove leading/trailing punctuation
    result = result.strip("._-")
    return result


def _build_column_mapping(headers: list[str]) -> dict[int, str]:
    """Map column indices to internal field names.

    Args:
        headers: Raw header strings from the file.

    Returns:
        Dict of ``{column_index: field_name}``.

    Raises:
        ValueError: If a required field is missing from the headers.
    """
    mapping: dict[int, str] = {}
    found_fields: set[str] = set()

    for idx, raw in enumerate(headers):
        normalised = _normalise_header(raw)
        field = _COLUMN_ALIASES.get(normalised)
        if field:
            mapping[idx] = field
            found_fields.add(field)

    missing = _REQUIRED_FIELDS - found_fields
    if missing:
        raise ValueError(
            f"Columnas requeridas faltantes: {', '.join(sorted(missing))}. "
            f"Columnas detectadas: {[h.strip() for h in headers]}"
        )

    return mapping


# ══════════════════════════════════════════════════════════════════════════════
# Row validation
# ══════════════════════════════════════════════════════════════════════════════


def _validate_row(
    values: dict[str, str],
    fila_num: int,
    mapping: dict[int, str],
    raw_row: list[str],
) -> tuple[FilaPadron | None, ErrorParseo | None]:
    """Parse and validate a single row.

    Args:
        values: Dict of ``{field_name: cell_value}``.
        fila_num: 1-based row number for error reporting.
        mapping: Column index → field name mapping.
        raw_row: Original list of cell values (for reference).

    Returns:
        Tuple of ``(FilaPadron, None)`` on success or
        ``(None, ErrorParseo)`` on error.
    """
    legajo = (values.get("legajo") or "").strip()
    apellido = (values.get("apellido") or "").strip()
    nombre = (values.get("nombre") or "").strip()
    email = (values.get("email") or "").strip()
    dni = (values.get("dni") or "").strip() or None

    # Required fields
    if not legajo:
        return None, ErrorParseo(fila_num, "Legajo vacío en fila")
    if not apellido:
        return None, ErrorParseo(fila_num, "Apellido vacío en fila")
    if not nombre:
        return None, ErrorParseo(fila_num, "Nombre vacío en fila")
    if not email:
        return None, ErrorParseo(fila_num, "Email vacío en fila")

    # Basic email format check
    if "@" not in email or "." not in email.split("@")[-1]:
        return None, ErrorParseo(fila_num, f"Formato de email inválido: {email}")

    return FilaPadron(
        legajo=legajo,
        apellido=apellido,
        nombre=nombre,
        email=email,
        dni=dni,
        fila_num=fila_num,
    ), None


# ══════════════════════════════════════════════════════════════════════════════
# Format detection
# ══════════════════════════════════════════════════════════════════════════════


def _detect_format(filename: str) -> str:
    """Detect file format from filename extension.

    Args:
        filename: Original filename.

    Returns:
        ``"xlsx"``, ``"xls"``, ``"csv"``, or ``""`` if unknown.

    Raises:
        ValueError: If the format is not supported.
    """
    lower = filename.lower()
    if lower.endswith(".xlsx"):
        return "xlsx"
    if lower.endswith(".xls"):
        return "xls"
    if lower.endswith(".csv"):
        return "csv"
    raise ValueError(
        f"Formato de archivo no soportado: {filename}. "
        f"Use archivos .xlsx, .xls o .csv"
    )


# ══════════════════════════════════════════════════════════════════════════════
# CSV parser
# ══════════════════════════════════════════════════════════════════════════════


def _parse_csv(file_obj: IO) -> list[list[str]]:
    """Parse CSV content, auto-detecting dialect.

    Args:
        file_obj: Text IO stream.

    Returns:
        List of rows, where each row is a list of cell strings.
    """
    content = file_obj.read()
    # Try UTF-8 with BOM first, then UTF-8, then latin-1
    if content.startswith("\ufeff"):
        content = content.lstrip("\ufeff")
    elif content[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise ValueError("CSV con UTF-16 no soportado. Guarde como UTF-8.")

    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(content[:4096])
    except csv.Error:
        dialect = csv.excel  # fallback to comma-delimited

    reader = csv.reader(io.StringIO(content), dialect)
    return [row for row in reader]


# ══════════════════════════════════════════════════════════════════════════════
# XLSX parser
# ══════════════════════════════════════════════════════════════════════════════


def _parse_xlsx(file_obj: BinaryIO) -> list[list[str]]:
    """Parse XLSX content using openpyxl.

    Args:
        file_obj: Binary IO stream.

    Returns:
        List of rows, where each row is a list of cell strings.
    """
    import openpyxl

    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError("El archivo XLSX no tiene hojas activas")

    rows: list[list[str]] = []
    for row in ws.iter_rows(values_only=True):
        rows.append([str(c) if c is not None else "" for c in row])

    wb.close()
    return rows


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════


async def parse_padron_file(
    file_bytes: bytes,
    filename: str,
    materia_id: str | UUID | None = None,
    preview_rows: int = 10,
) -> FileParseResult:
    """Parse a roster file and return a preview result.

    This is the main entry point for the file parser.

    Args:
        file_bytes: Raw file content as bytes.
        filename: Original filename (used for format detection).
        materia_id: Optional materia UUID (stored in result metadata).
        preview_rows: Number of rows to include in the preview
            (0 = return all parsed rows).

    Returns:
        A ``FileParseResult`` containing parsed rows, errors, and
        metadata.
    """
    fmt = _detect_format(filename)

    # Parse raw rows
    if fmt in ("xlsx", "xls"):
        raw_rows = _parse_xlsx(io.BytesIO(file_bytes))
    elif fmt == "csv":
        text = file_bytes.decode("utf-8-sig")
        raw_rows = _parse_csv(io.StringIO(text))
    else:
        raise ValueError(f"Formato no soportado: {fmt}")

    if not raw_rows:
        return FileParseResult(formato=fmt, nombre_archivo=filename)

    # First non-empty row is the header
    header_row_idx = 0
    while header_row_idx < len(raw_rows) and not any(
        cell.strip() for cell in raw_rows[header_row_idx]
    ):
        header_row_idx += 1

    if header_row_idx >= len(raw_rows):
        return FileParseResult(formato=fmt, nombre_archivo=filename)

    headers = raw_rows[header_row_idx]

    try:
        mapping = _build_column_mapping(headers)
    except ValueError as exc:
        # Return as a single global error
        result = FileParseResult(formato=fmt, nombre_archivo=filename)
        result.total_filas = len(raw_rows) - header_row_idx - 1
        result.errores.append(ErrorParseo(0, str(exc)))
        return result

    # Parse data rows
    filas: list[FilaPadron] = []
    errores: list[ErrorParseo] = []
    total_data_rows = 0

    for i in range(header_row_idx + 1, len(raw_rows)):
        raw_row = raw_rows[i]
        # Skip completely empty rows
        if not any(cell.strip() for cell in raw_row):
            continue

        total_data_rows += 1
        fila_num = total_data_rows

        values: dict[str, str] = {}
        for col_idx, field in mapping.items():
            if col_idx < len(raw_row):
                values[field] = raw_row[col_idx]
            else:
                values[field] = ""

        parsed, error = _validate_row(values, fila_num, mapping, raw_row)
        if parsed:
            filas.append(parsed)
        if error:
            errores.append(error)

    # If preview requested, truncate filas but keep total count
    total_ok = len(filas)
    if preview_rows > 0 and len(filas) > preview_rows:
        filas = filas[:preview_rows]

    return FileParseResult(
        filas=filas,
        errores=errores,
        total_filas=total_data_rows,
        formato=fmt,
        nombre_archivo=filename,
    )
