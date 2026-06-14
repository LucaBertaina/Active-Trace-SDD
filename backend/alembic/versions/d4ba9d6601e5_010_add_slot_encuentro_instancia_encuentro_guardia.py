"""010_add_slot_encuentro_instancia_encuentro_guardia

Creates the ``slot_encuentro``, ``instancia_encuentro`` and ``guardia``
tables for the Encuentros y Guardias module (Épica 6, C-13).

This migration also creates the new enum types ``dia_semana``,
``estado_encuentro`` and ``estado_guardia``.

Revision ID: d4ba9d6601e5
Revises: f0a1b2c3d4e5
Create Date: 2026-06-11 12:30:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d4ba9d6601e5"
down_revision: Union[str, Sequence[str], None] = "f0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create slot_encuentro, instancia_encuentro and guardia tables."""

    # ── slot_encuentro table ─────────────────────────────────────────
    op.create_table(
        "slot_encuentro",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("asignacion_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("hora", sa.Time(), nullable=False),
        sa.Column(
            "dia_semana",
            sa.Enum(
                "Lunes", "Martes", "Miercoles", "Jueves",
                "Viernes", "Sabado", "Domingo",
                name="dia_semana",
                create_constraint=True,
            ),
            nullable=True,
        ),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("cant_semanas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fecha_unica", sa.Date(), nullable=True),
        sa.Column("meet_url", sa.String(500), nullable=True),
        sa.Column(
            "vig_desde", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("vig_hasta", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("comentario", sa.String(1000), nullable=True),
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
            name="fk_slot_encuentro_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["asignacion_id"], ["asignacion.id"],
            name="fk_slot_encuentro_asignacion",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_slot_encuentro_materia",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_slot_encuentro_materia_id", "slot_encuentro", ["materia_id"],
    )
    op.create_index(
        "ix_slot_encuentro_tenant_materia",
        "slot_encuentro", ["tenant_id", "materia_id"],
    )

    # ── instancia_encuentro table ────────────────────────────────────
    op.create_table(
        "instancia_encuentro",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("slot_id", sa.UUID(), nullable=True),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("hora", sa.Time(), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "Programado", "Realizado", "Cancelado",
                name="estado_encuentro",
                create_constraint=True,
            ),
            nullable=False,
            server_default="Programado",
        ),
        sa.Column("meet_url", sa.String(500), nullable=True),
        sa.Column("video_url", sa.String(500), nullable=True),
        sa.Column("comentario", sa.String(1000), nullable=True),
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
            name="fk_instancia_encuentro_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["slot_id"], ["slot_encuentro.id"],
            name="fk_instancia_encuentro_slot",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_instancia_encuentro_materia",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_instancia_encuentro_slot_id", "instancia_encuentro", ["slot_id"],
    )
    op.create_index(
        "ix_instancia_encuentro_materia_id", "instancia_encuentro", ["materia_id"],
    )
    op.create_index(
        "ix_instancia_encuentro_fecha", "instancia_encuentro", ["fecha"],
    )
    op.create_index(
        "ix_instancia_encuentro_tenant_materia",
        "instancia_encuentro", ["tenant_id", "materia_id"],
    )

    # ── guardia table ────────────────────────────────────────────────
    op.create_table(
        "guardia",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("asignacion_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("carrera_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column(
            "dia",
            sa.Enum(
                "Lunes", "Martes", "Miercoles", "Jueves",
                "Viernes", "Sabado", "Domingo",
                name="dia_semana",
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("horario", sa.Time(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "Pendiente", "Realizada", "Cancelada",
                name="estado_guardia",
                create_constraint=True,
            ),
            nullable=False,
            server_default="Pendiente",
        ),
        sa.Column("comentarios", sa.String(1000), nullable=True),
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
            name="fk_guardia_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["asignacion_id"], ["asignacion.id"],
            name="fk_guardia_asignacion",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_guardia_materia",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["carrera_id"], ["carrera.id"],
            name="fk_guardia_carrera",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_guardia_cohorte",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_guardia_asignacion_id", "guardia", ["asignacion_id"],
    )
    op.create_index(
        "ix_guardia_materia_id", "guardia", ["materia_id"],
    )
    op.create_index(
        "ix_guardia_tenant_estado",
        "guardia", ["tenant_id", "estado"],
    )


def downgrade() -> None:
    """Drop guardia, instancia_encuentro, slot_encuentro tables and enums."""
    op.drop_table("guardia")
    op.drop_table("instancia_encuentro")
    op.drop_table("slot_encuentro")

    sa.Enum(name="estado_guardia").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="estado_encuentro").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="dia_semana").drop(op.get_bind(), checkfirst=True)
