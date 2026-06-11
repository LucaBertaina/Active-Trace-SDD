"""Tests for VersionPadron and EntradaPadron ORM models.

Uses SQLAlchemy inspect() to verify column definitions, inheritance,
and constraints. Persistence tests are handled in test_c09_repositories.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import inspect

from app.core.database import Base
from app.core.security import hash_email
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


# ══════════════════════════════════════════════════════════════════════════════
# VersionPadron — column inspection
# ══════════════════════════════════════════════════════════════════════════════


class TestVersionPadronModel:
    """VersionPadron inherits mixins and has expected columns."""

    def _get_model(self):
        from app.models.padron import VersionPadron
        return VersionPadron

    def test_inherits_mixins(self):
        """VersionPadron inherits both TimeStampedMixin and TenantScopedMixin."""
        VersionPadron = self._get_model()
        assert issubclass(VersionPadron, TimeStampedMixin)
        assert issubclass(VersionPadron, TenantScopedMixin)

    def test_has_expected_columns(self):
        """VersionPadron has all expected columns."""
        VersionPadron = self._get_model()
        mapper = inspect(VersionPadron)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "materia_id" in col_names
        assert "cohorte_id" in col_names
        assert "activa" in col_names
        assert "cargado_por" in col_names
        assert "cargado_at" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names
        assert "deleted_at" in col_names

    def test_activa_has_default(self):
        """activa column has a server default value."""
        VersionPadron = self._get_model()
        col = [c for c in inspect(VersionPadron).columns if c.name == "activa"][0]
        # Has a default (either Python-side or server-side)
        has_default = col.default is not None
        has_server_default = col.server_default is not None
        assert has_default or has_server_default

    def test_table_name(self):
        """Table name is version_padron."""
        VersionPadron = self._get_model()
        assert VersionPadron.__tablename__ == "version_padron"


# ══════════════════════════════════════════════════════════════════════════════
# EntradaPadron — column inspection
# ══════════════════════════════════════════════════════════════════════════════


class TestEntradaPadronModel:
    """EntradaPadron inherits mixins and has expected columns."""

    def _get_model(self):
        from app.models.padron import EntradaPadron
        return EntradaPadron

    def test_inherits_mixins(self):
        """EntradaPadron inherits both mixins."""
        EntradaPadron = self._get_model()
        assert issubclass(EntradaPadron, TimeStampedMixin)
        assert issubclass(EntradaPadron, TenantScopedMixin)

    def test_has_expected_columns(self):
        """EntradaPadron has all expected columns including email_hash."""
        EntradaPadron = self._get_model()
        mapper = inspect(EntradaPadron)
        col_names = {c.name for c in mapper.columns}

        assert "id" in col_names
        assert "tenant_id" in col_names
        assert "version_id" in col_names
        assert "usuario_id" in col_names
        assert "nombre" in col_names
        assert "apellidos" in col_names
        assert "email" in col_names
        assert "email_hash" in col_names
        assert "legajo" in col_names
        assert "dni" in col_names
        assert "comision" in col_names
        assert "regional" in col_names

    def test_legajo_nullable(self):
        """legajo column is nullable."""
        EntradaPadron = self._get_model()
        col = [c for c in inspect(EntradaPadron).columns if c.name == "legajo"][0]
        assert col.nullable is True

    def test_dni_nullable(self):
        """dni column is nullable."""
        EntradaPadron = self._get_model()
        col = [c for c in inspect(EntradaPadron).columns if c.name == "dni"][0]
        assert col.nullable is True

    def test_usuario_id_nullable(self):
        """usuario_id column is nullable."""
        EntradaPadron = self._get_model()
        col = [c for c in inspect(EntradaPadron).columns if c.name == "usuario_id"][0]
        assert col.nullable is True

    def test_comision_nullable(self):
        """comision column is nullable."""
        EntradaPadron = self._get_model()
        col = [c for c in inspect(EntradaPadron).columns if c.name == "comision"][0]
        assert col.nullable is True

    def test_regional_nullable(self):
        """regional column is nullable."""
        EntradaPadron = self._get_model()
        col = [c for c in inspect(EntradaPadron).columns if c.name == "regional"][0]
        assert col.nullable is True

    def test_email_hash_has_index(self):
        """email_hash column has an index for fast lookups."""
        EntradaPadron = self._get_model()
        idx_cols = set()
        for idx in EntradaPadron.__table__.indexes:
            for col in idx.columns:
                idx_cols.add(col.name)
        assert "email_hash" in idx_cols

    def test_table_name(self):
        """Table name is entrada_padron."""
        EntradaPadron = self._get_model()
        assert EntradaPadron.__tablename__ == "entrada_padron"


# ══════════════════════════════════════════════════════════════════════════════
# Model relationships (referential integrity checks)
# ══════════════════════════════════════════════════════════════════════════════


class TestRelationships:
    """FK constraints are defined correctly."""

    def test_version_padron_has_materia_fk(self):
        """VersionPadron.materia_id is a FK to materia.id."""
        from app.models.padron import VersionPadron
        col = [c for c in inspect(VersionPadron).columns if c.name == "materia_id"][0]
        assert len(col.foreign_keys) > 0

    def test_version_padron_has_cohorte_fk(self):
        """VersionPadron.cohorte_id is a FK to cohorte.id."""
        from app.models.padron import VersionPadron
        col = [c for c in inspect(VersionPadron).columns if c.name == "cohorte_id"][0]
        assert len(col.foreign_keys) > 0

    def test_entrada_padron_has_version_fk_with_cascade(self):
        """EntradaPadron.version_id is a FK to version_padron.id with CASCADE."""
        from app.models.padron import EntradaPadron
        col = [c for c in inspect(EntradaPadron).columns if c.name == "version_id"][0]
        fks = list(col.foreign_keys)
        assert len(fks) > 0
        # Check cascade delete
        from sqlalchemy.schema import ForeignKey
        fk = fks[0]
        assert fk.ondelete == "CASCADE"

    def test_entrada_padron_has_usuario_fk(self):
        """EntradaPadron.usuario_id is a FK to user.id."""
        from app.models.padron import EntradaPadron
        col = [c for c in inspect(EntradaPadron).columns if c.name == "usuario_id"][0]
        assert len(col.foreign_keys) > 0


# ══════════════════════════════════════════════════════════════════════════════
# Model helpers (email_hash)
# ══════════════════════════════════════════════════════════════════════════════


class TestEmailHash:
    """email_hash utility is deterministic and stable."""

    def test_hash_email_is_deterministic(self):
        """Same email always produces the same hash."""
        email = "Test@Example.COM"
        h1 = hash_email(email)
        h2 = hash_email(email)
        assert h1 == h2

    def test_hash_email_normalizes_case(self):
        """hash_email lowercases before hashing."""
        h1 = hash_email("Test@Example.COM")
        h2 = hash_email("test@example.com")
        assert h1 == h2

    def test_hash_email_strips_whitespace(self):
        """hash_email strips whitespace before hashing."""
        h1 = hash_email("  test@example.com  ")
        h2 = hash_email("test@example.com")
        assert h1 == h2

    def test_hash_email_returns_hex_string(self):
        """hash_email returns a 64-char hex string (SHA-256)."""
        h = hash_email("test@example.com")
        assert isinstance(h, str)
        assert len(h) == 64
        # All valid hex chars
        int(h, 16)
