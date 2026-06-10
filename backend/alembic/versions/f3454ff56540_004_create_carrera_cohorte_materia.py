"""004_create_carrera_cohorte_materia

Creates ENUM type ``estado_entidad`` and tables ``carrera``, ``cohorte``,
``materia`` with all columns, PKs, FKs, and unique constraints.

Revision ID: f3454ff56540
Revises: 2e0bd65bc346
Create Date: 2026-06-09 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f3454ff56540"
down_revision: Union[str, Sequence[str], None] = "2e0bd65bc346"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema — create ENUM type and all three tables."""
    # ── Create ENUM type ────────────────────────────────────────────
    sa.Enum("ACTIVA", "INACTIVA", name="estado_entidad").create(op.get_bind())

    # ── Create carrera table ────────────────────────────────────────
    op.create_table(
        "carrera",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column(
            "estado",
            postgresql.ENUM("ACTIVA", "INACTIVA", name="estado_entidad", create_type=False),
            nullable=False,
            server_default="ACTIVA",
        ),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name="fk_carrera_tenant"),
        sa.UniqueConstraint("tenant_id", "codigo", name="uq_carrera_tenant_codigo"),
    )

    # ── Create cohorte table ────────────────────────────────────────
    op.create_table(
        "cohorte",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("carrera_id", sa.UUID(), nullable=False),
        sa.Column("nombre", sa.String(50), nullable=False),
        sa.Column("anio", sa.Integer(), nullable=False),
        sa.Column("vig_desde", sa.Date(), nullable=False),
        sa.Column("vig_hasta", sa.Date(), nullable=True),
        sa.Column(
            "estado",
            postgresql.ENUM("ACTIVA", "INACTIVA", name="estado_entidad", create_type=False),
            nullable=False,
            server_default="ACTIVA",
        ),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name="fk_cohorte_tenant"),
        sa.ForeignKeyConstraint(["carrera_id"], ["carrera.id"], name="fk_cohorte_carrera"),
        sa.UniqueConstraint("tenant_id", "carrera_id", "nombre", name="uq_cohorte_tenant_carrera_nombre"),
    )

    # ── Create materia table ────────────────────────────────────────
    op.create_table(
        "materia",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column(
            "estado",
            postgresql.ENUM("ACTIVA", "INACTIVA", name="estado_entidad", create_type=False),
            nullable=False,
            server_default="ACTIVA",
        ),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name="fk_materia_tenant"),
        sa.UniqueConstraint("tenant_id", "codigo", name="uq_materia_tenant_codigo"),
    )


def downgrade() -> None:
    """Downgrade schema — drop all three tables and ENUM type."""
    op.drop_table("materia")
    op.drop_table("cohorte")
    op.drop_table("carrera")
    sa.Enum("ACTIVA", "INACTIVA", name="estado_entidad").drop(op.get_bind())
