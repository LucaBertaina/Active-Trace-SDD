"""Tests for the padron file parser — XLSX/CSV parsing, column mapping, validation.

Creates real Excel files via ``openpyxl`` for integration tests.
"""

from __future__ import annotations

import io
import csv
import pytest

from app.services.padron_file_parser import (
    FilaPadron,
    ErrorParseo,
    FileParseResult,
    _normalise_header,
    _build_column_mapping,
    _validate_row,
    _detect_format,
    _parse_csv,
    _parse_xlsx,
    parse_padron_file,
)


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _make_xlsx_bytes(headers: list[str], data: list[list[str]]) -> bytes:
    """Create an XLSX file in memory and return its bytes."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for row in data:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def _make_csv_bytes(headers: list[str], data: list[list[str]]) -> bytes:
    """Create a CSV file in memory and return its bytes (UTF-8)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in data:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


# ══════════════════════════════════════════════════════════════════════════════
# _normalise_header
# ══════════════════════════════════════════════════════════════════════════════


class TestNormaliseHeader:
    def test_lowercases(self):
        assert _normalise_header("Legajo") == "legajo"

    def test_strips_spaces(self):
        assert _normalise_header("  Legajo  ") == "legajo"

    def test_removes_accents(self):
        assert _normalise_header("Número de Legajo") == "numero_de_legajo"
        assert _normalise_header("Correo Electrónico") == "correo_electronico"

    def test_replaces_underscores(self):
        assert _normalise_header("nro_legajo") == "nro_legajo"

    def test_handles_empty(self):
        assert _normalise_header("") == ""


# ══════════════════════════════════════════════════════════════════════════════
# _build_column_mapping
# ══════════════════════════════════════════════════════════════════════════════


class TestBuildColumnMapping:
    def test_standard_headers(self):
        headers = ["Legajo", "Apellido", "Nombre", "Email"]
        mapping = _build_column_mapping(headers)
        assert mapping == {0: "legajo", 1: "apellido", 2: "nombre", 3: "email"}

    def test_variant_names(self):
        headers = ["Matrícula", "Apellidos", "Nombres", "Correo Electrónico", "DNI"]
        mapping = _build_column_mapping(headers)
        assert mapping[0] == "legajo"
        assert mapping[1] == "apellido"
        assert mapping[2] == "nombre"
        assert mapping[3] == "email"
        assert mapping[4] == "dni"

    def test_missing_required_raises(self):
        headers = ["Legajo", "Apellido"]
        with pytest.raises(ValueError, match="email"):
            _build_column_mapping(headers)

    def test_with_extra_columns(self):
        headers = ["Legajo", "Apellido", "Nombre", "Email", "Nota", "Curso"]
        mapping = _build_column_mapping(headers)
        assert len(mapping) == 4

    def test_empty_headers_raises(self):
        with pytest.raises(ValueError, match="email"):
            _build_column_mapping([])


# ══════════════════════════════════════════════════════════════════════════════
# _validate_row
# ══════════════════════════════════════════════════════════════════════════════


class TestValidateRow:
    def test_valid_row(self):
        values = {"legajo": "12345", "apellido": "Pérez", "nombre": "Juan", "email": "juan@test.com", "dni": "30123456"}
        parsed, error = _validate_row(values, 1, {0: "legajo"}, [])
        assert parsed is not None
        assert error is None
        assert parsed.legajo == "12345"
        assert parsed.apellido == "Pérez"
        assert parsed.nombre == "Juan"
        assert parsed.email == "juan@test.com"
        assert parsed.dni == "30123456"
        assert parsed.fila_num == 1

    def test_valid_row_no_dni(self):
        values = {"legajo": "12345", "apellido": "Pérez", "nombre": "Juan", "email": "juan@test.com"}
        parsed, error = _validate_row(values, 2, {}, [])
        assert parsed is not None
        assert parsed.dni is None

    def test_empty_legajo(self):
        values = {"legajo": "", "apellido": "Pérez", "nombre": "Juan", "email": "juan@test.com"}
        parsed, error = _validate_row(values, 3, {}, [])
        assert parsed is None
        assert error is not None
        assert "Legajo" in error.mensaje

    def test_empty_apellido(self):
        values = {"legajo": "123", "apellido": "", "nombre": "Juan", "email": "juan@test.com"}
        parsed, error = _validate_row(values, 4, {}, [])
        assert parsed is None
        assert "Apellido" in error.mensaje

    def test_empty_nombre(self):
        values = {"legajo": "123", "apellido": "Pérez", "nombre": "", "email": "juan@test.com"}
        parsed, error = _validate_row(values, 5, {}, [])
        assert parsed is None
        assert "Nombre" in error.mensaje

    def test_empty_email(self):
        values = {"legajo": "123", "apellido": "Pérez", "nombre": "Juan", "email": ""}
        parsed, error = _validate_row(values, 6, {}, [])
        assert parsed is None
        assert "Email" in error.mensaje

    def test_invalid_email(self):
        values = {"legajo": "123", "apellido": "Pérez", "nombre": "Juan", "email": "not-an-email"}
        parsed, error = _validate_row(values, 7, {}, [])
        assert parsed is None
        assert "email" in error.mensaje.lower()

    def test_strips_whitespace(self):
        values = {"legajo": "  12345  ", "apellido": "  Pérez  ", "nombre": "  Juan  ", "email": "  juan@test.com  "}
        parsed, error = _validate_row(values, 8, {}, [])
        assert parsed is not None
        assert parsed.legajo == "12345"
        assert parsed.apellido == "Pérez"
        assert parsed.nombre == "Juan"
        assert parsed.email == "juan@test.com"


# ══════════════════════════════════════════════════════════════════════════════
# _detect_format
# ══════════════════════════════════════════════════════════════════════════════


class TestDetectFormat:
    def test_xlsx(self):
        assert _detect_format("padron.xlsx") == "xlsx"

    def test_xls(self):
        assert _detect_format("padron.xls") == "xls"

    def test_csv(self):
        assert _detect_format("padron.csv") == "csv"

    def test_unknown_raises(self):
        with pytest.raises(ValueError, match="no soportado"):
            _detect_format("padron.pdf")

    def test_case_insensitive(self):
        assert _detect_format("PADRON.CSV") == "csv"
        assert _detect_format("Padron.XLSX") == "xlsx"


# ══════════════════════════════════════════════════════════════════════════════
# _parse_csv
# ══════════════════════════════════════════════════════════════════════════════


class TestParseCSV:
    def test_simple_csv(self):
        csv_text = "a,b,c\n1,2,3\n4,5,6\n"
        rows = _parse_csv(io.StringIO(csv_text))
        assert rows == [
            ["a", "b", "c"],
            ["1", "2", "3"],
            ["4", "5", "6"],
        ]

    def test_csv_with_bom(self):
        csv_text = "\ufeffa,b,c\n1,2,3\n"
        rows = _parse_csv(io.StringIO(csv_text))
        assert rows == [
            ["a", "b", "c"],
            ["1", "2", "3"],
        ]

    def test_csv_with_semicolon(self):
        csv_text = "a;b;c\n1;2;3\n"
        rows = _parse_csv(io.StringIO(csv_text))
        # The sniffer should detect semicolon delimiter
        assert rows == [
            ["a", "b", "c"],
            ["1", "2", "3"],
        ]

    def test_empty_file(self):
        rows = _parse_csv(io.StringIO(""))
        assert rows == []


# ══════════════════════════════════════════════════════════════════════════════
# _parse_xlsx
# ══════════════════════════════════════════════════════════════════════════════


class TestParseXLSX:
    def test_simple_xlsx(self):
        bytes_ = _make_xlsx_bytes(["a", "b"], [["1", "2"], ["3", "4"]])
        rows = _parse_xlsx(io.BytesIO(bytes_))
        assert rows == [
            ["a", "b"],
            ["1", "2"],
            ["3", "4"],
        ]

    def test_empty_xlsx(self):
        bytes_ = _make_xlsx_bytes([], [])
        rows = _parse_xlsx(io.BytesIO(bytes_))
        assert rows == []

    def test_xlsx_with_none_cells(self):
        """None cells become empty strings."""
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["a", "b"])
        ws.append([1, None])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        rows = _parse_xlsx(buf)
        assert rows[1] == ["1", ""]


# ══════════════════════════════════════════════════════════════════════════════
# parse_padron_file — integration
# ══════════════════════════════════════════════════════════════════════════════


class TestParsePadronFileXLSX:
    """End-to-end XLSX parsing."""

    HEADERS = ["Legajo", "Apellido", "Nombre", "Email", "DNI"]

    @pytest.fixture
    def good_data(self):
        return _make_xlsx_bytes(self.HEADERS, [
            ["1001", "García", "Ana", "ana@test.com", "40123456"],
            ["1002", "López", "Carlos", "carlos@test.com", ""],
        ])

    async def test_parses_valid_xlsx(self, good_data):
        result = await parse_padron_file(good_data, "padron.xlsx")
        assert result.formato == "xlsx"
        assert result.total_filas == 2
        assert len(result.filas) == 2
        assert result.filas[0].legajo == "1001"
        assert result.filas[0].email == "ana@test.com"
        assert result.filas[1].dni is None
        assert len(result.errores) == 0

    async def test_preview_limits_rows(self):
        data = _make_xlsx_bytes(self.HEADERS, [
            [str(i), f"Ap{i}", f"No{i}", f"e{i}@t.com"] for i in range(20)
        ])
        result = await parse_padron_file(data, "pad.xlsx", preview_rows=5)
        assert len(result.filas) == 5
        assert result.total_filas == 20

    async def test_preview_zero_returns_all(self):
        data = _make_xlsx_bytes(self.HEADERS, [
            [str(i), f"Ap{i}", f"No{i}", f"e{i}@t.com"] for i in range(20)
        ])
        result = await parse_padron_file(data, "pad.xlsx", preview_rows=0)
        assert len(result.filas) == 20

    async def test_invalid_email_reported(self):
        data = _make_xlsx_bytes(self.HEADERS, [
            ["1001", "X", "Y", "bad-email"],
        ])
        result = await parse_padron_file(data, "pad.xlsx")
        assert len(result.errores) == 1
        assert result.errores[0].fila_num == 1
        assert "email" in result.errores[0].mensaje.lower()
        assert len(result.filas) == 0

    async def test_missing_column_reported(self):
        data = _make_xlsx_bytes(["Legajo", "Apellido"], [
            ["1001", "García"],
        ])
        result = await parse_padron_file(data, "pad.xlsx")
        assert len(result.errores) == 1
        assert result.errores[0].fila_num == 0  # global error
        assert "email" in result.errores[0].mensaje.lower()

    async def test_empty_file(self):
        data = _make_xlsx_bytes([], [])
        result = await parse_padron_file(data, "pad.xlsx")
        assert result.total_filas == 0
        assert len(result.filas) == 0

    async def test_unknown_format_raises(self):
        with pytest.raises(ValueError, match="no soportado"):
            await parse_padron_file(b"data", "padron.pdf")


class TestParsePadronFileCSV:
    """End-to-end CSV parsing."""

    HEADERS = ["Legajo", "Apellido", "Nombre", "Email"]

    async def test_parses_valid_csv(self):
        data = _make_csv_bytes(self.HEADERS, [
            ["1001", "García", "Ana", "ana@test.com"],
        ])
        result = await parse_padron_file(data, "alumnos.csv")
        assert result.formato == "csv"
        assert result.total_filas == 1
        assert result.filas[0].legajo == "1001"

    async def test_csv_with_extra_columns(self):
        data = _make_csv_bytes(
            ["Legajo", "Apellido", "Nombre", "Email", "Nota", "Observación"],
            [["1001", "García", "Ana", "ana@test.com", "8", "Bien"]],
        )
        result = await parse_padron_file(data, "alumnos.csv")
        assert len(result.filas) == 1
        assert len(result.errores) == 0

    async def test_skips_empty_rows(self):
        data = _make_csv_bytes(self.HEADERS, [
            ["1001", "A", "B", "a@b.com"],
            ["", "", "", ""],
            ["1002", "C", "D", "c@d.com"],
        ])
        result = await parse_padron_file(data, "alumnos.csv")
        assert result.total_filas == 2
        assert len(result.filas) == 2

    async def test_csv_with_bom(self):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(self.HEADERS)
        writer.writerow(["1001", "A", "B", "a@b.com"])
        csv_bytes = "\ufeff" + buf.getvalue()
        result = await parse_padron_file(csv_bytes.encode("utf-8"), "alumnos.csv")
        assert len(result.filas) == 1

    async def test_csv_empty_file(self):
        result = await parse_padron_file(b"", "alumnos.csv")
        assert result.total_filas == 0
