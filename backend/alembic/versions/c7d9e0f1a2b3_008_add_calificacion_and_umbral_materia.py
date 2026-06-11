"""008_add_calificacion_and_umbral_materia

Creates the ``calificacion`` table (individual grade records per student
per activity) and the ``umbral_materia`` table (configurable pass threshold
per teaching assignment), both with tenant isolation, soft-delete support,
and appropriate indices.

Revision ID: c7d9e0f1a2b3_008
Revises: c7d9e0f1a2b3
Create Date: 2026-06-10 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c7d9e0f1a2b3_008"
down_revision: Union[str, Sequence[str], None] = "c7d9e0f1a2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create calificacion and umbral_materia tables with indices."""

    # ── calificacion ────────────────────────────────────────────────────
    op.create_table(
        "calificacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("carrera_id", sa.UUID(), nullable=True),
        sa.Column("cohorte_id", sa.UUID(), nullable=True),
        sa.Column("entrada_padron_id", sa.UUID(), nullable=False),
        sa.Column("actividad_nombre", sa.String(255), nullable=False),
        sa.Column("nota", sa.String(50), nullable=False),
        sa.Column("es_numerica", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "origen",
            sa.Enum("Importado", "Manual", name="origen_calificacion", create_constraint=True),
            nullable=False,
        ),
        sa.Column("metadata_", postgresql.JSONB(), nullable=True),
        sa.Column("cargado_por", sa.UUID(), nullable=False),
        sa.Column("importado_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "deleted_at", sa.TIMESTAMP(timezone=True), nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_calificacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_calificacion_materia_id",
        ),
        sa.ForeignKeyConstraint(
            ["carrera_id"], ["carrera.id"],
            name="fk_calificacion_carrera_id",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_calificacion_cohorte_id",
        ),
        sa.ForeignKeyConstraint(
            ["entrada_padron_id"], ["entrada_padron.id"],
            name="fk_calificacion_entrada_padron_id",
        ),
        sa.ForeignKeyConstraint(
            ["cargado_por"], ["user.id"],
            name="fk_calificacion_cargado_por",
        ),
    )

    op.create_index(
        "ix_calificacion_tenant_materia",
        "calificacion",
        ["tenant_id", "materia_id"],
    )
    op.create_index(
        "ix_calificacion_tenant_materia_actividad",
        "calificacion",
        ["tenant_id", "materia_id", "actividad_nombre"],
    )
    op.create_index(
        "ix_calificacion_entrada_padron",
        "calificacion",
        ["tenant_id", "entrada_padron_id"],
    )

    # ── umbral_materia ──────────────────────────────────────────────────
    op.create_table(
        "umbral_materia",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("asignacion_id", sa.UUID(), nullable=False),
        sa.Column("umbral_pct", sa.Integer(), nullable=False, server_default="60"),
        sa.Column(
            "valores_aprobatorios",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[\"Satisfactorio\", \"Supera lo esperado\"]'::jsonb"),
        ),
        sa.Column("updated_by_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "deleted_at", sa.TIMESTAMP(timezone=True), nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_umbral_materia_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["asignacion_id"], ["asignacion.id"],
            name="fk_umbral_materia_asignacion_id",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["user.id"],
            name="fk_umbral_materia_updated_by_id",
        ),
        sa.UniqueConstraint(
            "tenant_id", "asignacion_id",
            name="uq_umbral_materia_tenant_asignacion",
        ),
    )

    op.create_index(
        "ix_umbral_materia_tenant_asignacion",
        "umbral_materia",
        ["tenant_id", "asignacion_id"],
    )


def downgrade() -> None:
    """Drop calificacion and umbral_materia tables."""
    op.drop_table("umbral_materia")
    op.drop_table("calificacion")
    # Drop the enum type created for origen_calificacion
    op.execute("DROP TYPE IF EXISTS origen_calificacion")
