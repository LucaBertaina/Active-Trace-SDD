"""013_add_tarea_and_comentario_tarea

Creates the ``tarea`` and ``comentario_tarea`` tables for the
internal task management module (C-16).

This migration also creates the enum type ``estado_tarea``.

Revision ID: b1c2d3e4f5g6
Revises: a3b4c5d6e7f8
Create Date: 2026-06-12 12:00:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b1c2d3e4f5g6"
down_revision: Union[str, Sequence[str], None] = "a3b4c5d6e7f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create tarea and comentario_tarea tables."""

    # ── Enum type (DO block = safe IF NOT EXISTS) ────────────────────
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'estado_tarea') THEN
                CREATE TYPE estado_tarea AS ENUM ('Pendiente', 'En progreso', 'Resuelta', 'Cancelada');
            END IF;
        END$$;
    """)

    # ── tarea table ──────────────────────────────────────────────────
    op.create_table(
        "tarea",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("materia_id", sa.UUID(), nullable=True),
        sa.Column(
            "asignado_a", sa.UUID(), nullable=False,
        ),
        sa.Column(
            "asignado_por", sa.UUID(), nullable=False,
        ),
        sa.Column(
            "estado",
            postgresql.ENUM("Pendiente", "En progreso", "Resuelta", "Cancelada",
                           name="estado_tarea", create_type=False),
            nullable=False, server_default=sa.text("'Pendiente'"),
        ),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("contexto_id", sa.UUID(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_tarea_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_tarea_materia_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["asignado_a"], ["user.id"],
            name="fk_tarea_asignado_a",
        ),
        sa.ForeignKeyConstraint(
            ["asignado_por"], ["user.id"],
            name="fk_tarea_asignado_por",
        ),
    )

    op.create_index(
        "ix_tarea_tenant_estado",
        "tarea", ["tenant_id", "deleted_at", "estado"],
    )
    op.create_index(
        "ix_tarea_tenant_asignado_a",
        "tarea", ["tenant_id", "deleted_at", "asignado_a"],
    )
    op.create_index(
        "ix_tarea_tenant_materia",
        "tarea", ["tenant_id", "deleted_at", "materia_id"],
    )

    # ── comentario_tarea table ───────────────────────────────────────
    op.create_table(
        "comentario_tarea",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("tarea_id", sa.UUID(), nullable=False),
        sa.Column("autor_id", sa.UUID(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_comentario_tarea_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["tarea_id"], ["tarea.id"],
            name="fk_comentario_tarea_tarea_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["autor_id"], ["user.id"],
            name="fk_comentario_tarea_autor_id",
        ),
    )

    op.create_index(
        "ix_comentario_tarea_tarea",
        "comentario_tarea", ["tarea_id"],
    )


def downgrade() -> None:
    """Drop tarea and comentario_tarea tables and enum type."""
    op.drop_table("comentario_tarea")
    op.drop_table("tarea")
    op.execute("DROP TYPE IF EXISTS estado_tarea")
