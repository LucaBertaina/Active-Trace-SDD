"""012_add_aviso_and_acknowledgment_aviso

Creates the ``aviso`` and ``acknowledgment_aviso`` tables for the
internal notice board module (C-15).

This migration also creates the enum types ``alcance_aviso`` and
``severidad_aviso``.

Revision ID: a3b4c5d6e7f8
Revises: 8724d736fd08
Create Date: 2026-06-12 12:00:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a3b4c5d6e7f8"
down_revision: Union[str, Sequence[str], None] = "8724d736fd08"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create aviso and acknowledgment_aviso tables."""

    # ── Enum types (DO block = safe IF NOT EXISTS) ───────────────────
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'alcance_aviso') THEN
                CREATE TYPE alcance_aviso AS ENUM ('Global', 'PorMateria', 'PorCohorte', 'PorRol');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'severidad_aviso') THEN
                CREATE TYPE severidad_aviso AS ENUM ('Info', 'Advertencia', 'Critico');
            END IF;
        END$$;
    """)

    # ── aviso table ──────────────────────────────────────────────────
    op.create_table(
        "aviso",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "alcance",
            postgresql.ENUM("Global", "PorMateria", "PorCohorte", "PorRol",
                           name="alcance_aviso", create_type=False),
            nullable=False,
        ),
        sa.Column("materia_id", sa.UUID(), nullable=True),
        sa.Column("cohorte_id", sa.UUID(), nullable=True),
        sa.Column("rol_destino", sa.String(100), nullable=True),
        sa.Column(
            "severidad",
            postgresql.ENUM("Info", "Advertencia", "Critico",
                           name="severidad_aviso", create_type=False),
            nullable=False,
        ),
        sa.Column("titulo", sa.String(300), nullable=False),
        sa.Column("cuerpo", sa.Text(), nullable=False),
        sa.Column("inicio_en", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("fin_en", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("orden", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("publicado_por", sa.UUID(), nullable=False),
        sa.Column("requiere_ack", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_aviso_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_aviso_materia_id",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_aviso_cohorte_id",
        ),
        sa.ForeignKeyConstraint(
            ["publicado_por"], ["user.id"],
            name="fk_aviso_publicado_por",
        ),
    )

    op.create_index(
        "ix_aviso_tenant_activo_vigencia",
        "aviso", ["tenant_id", "activo", "deleted_at", "inicio_en", "fin_en"],
    )
    op.create_index(
        "ix_aviso_alcance",
        "aviso", ["alcance", "tenant_id"],
    )

    # ── acknowledgment_aviso table ───────────────────────────────────
    op.create_table(
        "acknowledgment_aviso",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("aviso_id", sa.UUID(), nullable=False),
        sa.Column("usuario_id", sa.UUID(), nullable=False),
        sa.Column("confirmado_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "aviso_id", "usuario_id",
            name="uq_acknowledgment_aviso_aviso_usuario",
        ),
        sa.ForeignKeyConstraint(
            ["aviso_id"], ["aviso.id"],
            name="fk_acknowledgment_aviso_aviso_id",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["user.id"],
            name="fk_acknowledgment_aviso_usuario_id",
        ),
    )

    op.create_index(
        "ix_acknowledgment_aviso_aviso",
        "acknowledgment_aviso", ["aviso_id"],
    )
    op.create_index(
        "ix_acknowledgment_aviso_usuario",
        "acknowledgment_aviso", ["usuario_id"],
    )


def downgrade() -> None:
    """Drop aviso and acknowledgment_aviso tables and enum types."""
    op.drop_table("acknowledgment_aviso")
    op.drop_table("aviso")

    op.execute("DROP TYPE IF EXISTS alcance_aviso")
    op.execute("DROP TYPE IF EXISTS severidad_aviso")
