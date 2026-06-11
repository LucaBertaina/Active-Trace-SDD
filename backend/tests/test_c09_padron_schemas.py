"""Tests for padron Pydantic schemas.

Verifies serialization, extra='forbid', from_attributes support,
and field validation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.padron import (
    EntradaPadronOut,
    FilaPreview,
    ImportConfirmRequest,
    ImportPreviewResponse,
    ImportConfirmResponse,
    SyncMoodleRequest,
    VaciarResponse,
    VersionDetalleOut,
    VersionPadronOut,
)


class TestVersionPadronOut:
    """VersionPadronOut serializes version metadata."""

    def test_valid_output(self):
        data = {
            "id": uuid.uuid4(),
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "activa": True,
            "cargado_por": uuid.uuid4(),
            "cargado_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
            "total_entradas": 42,
        }
        s = VersionPadronOut(**data)
        assert s.activa is True
        assert s.total_entradas == 42

    def test_total_entradas_optional(self):
        data = {
            "id": uuid.uuid4(),
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "activa": False,
            "cargado_por": uuid.uuid4(),
            "cargado_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
        }
        s = VersionPadronOut(**data)
        assert s.total_entradas is None

    def test_extra_fields_forbidden(self):
        data = {
            "id": uuid.uuid4(),
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "activa": True,
            "cargado_por": uuid.uuid4(),
            "cargado_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
            "extra_field": "should_fail",
        }
        with pytest.raises(ValidationError):
            VersionPadronOut(**data)


class TestEntradaPadronOut:
    """EntradaPadronOut serializes entry data."""

    def test_valid_output_with_usuario(self):
        uid = uuid.uuid4()
        data = {
            "id": uuid.uuid4(),
            "version_id": uuid.uuid4(),
            "usuario_id": uid,
            "nombre": "Juan",
            "apellidos": "Pérez",
            "email": "juan@example.com",
            "email_hash": "a" * 64,
            "comision": "A",
            "regional": "Córdoba",
        }
        s = EntradaPadronOut(**data)
        assert s.usuario_id == uid
        assert s.tiene_usuario is True
        assert s.comision == "A"

    def test_valid_output_without_usuario(self):
        data = {
            "id": uuid.uuid4(),
            "version_id": uuid.uuid4(),
            "usuario_id": None,
            "nombre": "Ana",
            "apellidos": "García",
            "email": "ana@example.com",
            "email_hash": "b" * 64,
        }
        s = EntradaPadronOut(**data)
        assert s.usuario_id is None
        assert s.tiene_usuario is False


class TestImportConfirmRequest:
    """ImportConfirmRequest requires materia_id and cohorte_id."""

    def test_valid_request(self):
        data = {
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
        }
        s = ImportConfirmRequest(**data)
        assert s.materia_id is not None
        assert s.cohorte_id is not None

    def test_missing_fields_raises(self):
        with pytest.raises(ValidationError):
            ImportConfirmRequest(**{})

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            ImportConfirmRequest(
                materia_id=uuid.uuid4(),
                cohorte_id=uuid.uuid4(),
                extra="x",
            )


class TestImportPreviewResponse:
    """ImportPreviewResponse carries preview data."""

    def test_valid_response(self):
        data = {
            "columnas_detectadas": ["nombre", "apellidos", "email"],
            "filas": [
                FilaPreview(fila=1, nombre="Juan", apellidos="Pérez", email="juan@test.com"),
            ],
            "total_filas": 1,
            "advertencias": [],
            "valido": True,
        }
        s = ImportPreviewResponse(**data)
        assert s.valido is True
        assert len(s.filas) == 1
        assert s.filas[0].nombre == "Juan"


class TestImportConfirmResponse:
    """ImportConfirmResponse returns version summary."""

    def test_valid_response(self):
        data = {
            "version_id": uuid.uuid4(),
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "total_entradas": 100,
            "activa": True,
        }
        s = ImportConfirmResponse(**data)
        assert s.total_entradas == 100
        assert s.activa is True

    def test_advertencias_default_empty(self):
        data = {
            "version_id": uuid.uuid4(),
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "total_entradas": 0,
            "activa": False,
        }
        s = ImportConfirmResponse(**data)
        assert s.advertencias == []


class TestSyncMoodleRequest:
    """SyncMoodleRequest requires materia_id and cohorte_id."""

    def test_valid_request(self):
        data = {"materia_id": uuid.uuid4(), "cohorte_id": uuid.uuid4()}
        s = SyncMoodleRequest(**data)
        assert s.materia_id is not None


class TestVaciarResponse:
    """VaciarResponse returns counts."""

    def test_valid_response(self):
        data = {
            "versiones_afectadas": 2,
            "entradas_afectadas": 150,
            "materia_id": uuid.uuid4(),
        }
        s = VaciarResponse(**data)
        assert s.versiones_afectadas == 2
        assert s.entradas_afectadas == 150


class TestVersionDetalleOut:
    """VersionDetalleOut includes paginated entries."""

    def test_valid_output(self):
        vid = uuid.uuid4()
        data = {
            "id": vid,
            "materia_id": uuid.uuid4(),
            "cohorte_id": uuid.uuid4(),
            "activa": True,
            "cargado_por": uuid.uuid4(),
            "cargado_at": datetime.now(timezone.utc),
            "created_at": datetime.now(timezone.utc),
            "entries": [
                EntradaPadronOut(
                    id=uuid.uuid4(), version_id=vid,
                    nombre="A", apellidos="B",
                    email="a@b.com", email_hash="x" * 64,
                ),
            ],
            "total_entries": 1,
            "page": 1,
            "page_size": 20,
        }
        s = VersionDetalleOut(**data)
        assert len(s.entries) == 1
        assert s.total_entries == 1
        assert s.page == 1
