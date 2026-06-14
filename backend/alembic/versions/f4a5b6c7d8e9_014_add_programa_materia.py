"""014_add_programa_materia

Creates the ``programa_materia`` table for official program documents
(C-17).  This table stores the syllabus / program document associated
with a materia, carrera, and cohorte.

Revision ID: f4a5b6c7d8e9
Revises: b1c2d3e4f5g6
Create Date: 2026-06-13 14:00:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f4a5b6c7d8e9"
down_revision: Union[str, Sequence[str], None] = "b1c2d3e4f5g6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create programa_materia table."""
    op.create_table(
        "programa_materia",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False,
                   server_default=sa.text("now()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
                   server_default=sa.text("now()")),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("carrera_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("referencia_archivo", sa.String(length=500), nullable=True),
        sa.Column("cargado_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_programa_materia_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_programa_materia_materia",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["carrera_id"], ["carrera.id"],
            name="fk_programa_materia_carrera",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_programa_materia_cohorte",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_programa_materia_tenant",
        "programa_materia", ["tenant_id", "deleted_at"],
    )
    op.create_index(
        "ix_programa_materia_materia",
        "programa_materia", ["materia_id"],
    )
    op.create_index(
        "ix_programa_materia_carrera",
        "programa_materia", ["carrera_id"],
    )
    op.create_index(
        "ix_programa_materia_cohorte",
        "programa_materia", ["cohorte_id"],
    )


def downgrade() -> None:
    """Drop programa_materia table and indexes."""
    op.drop_index("ix_programa_materia_cohorte", table_name="programa_materia")
    op.drop_index("ix_programa_materia_carrera", table_name="programa_materia")
    op.drop_index("ix_programa_materia_materia", table_name="programa_materia")
    op.drop_index("ix_programa_materia_tenant", table_name="programa_materia")
    op.drop_table("programa_materia")
