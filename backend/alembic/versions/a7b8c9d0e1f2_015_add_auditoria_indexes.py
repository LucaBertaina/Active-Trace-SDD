"""015_add_auditoria_indexes

Adds composite indexes on ``audit_log`` and ``comunicacion`` to support
the aggregation queries introduced in C-19 (Panel de Auditoría / Métricas).

Indexes added:

1. ``ix_audit_log_aggregation`` on ``audit_log``:
   ``(tenant_id, fecha_hora, accion, actor_id, materia_id)`` — covers the
   most common filter columns for ``GROUP BY`` queries.

2. ``ix_comunicacion_status_dist`` on ``comunicacion``:
   ``(tenant_id, estado, enviado_por, materia_id)`` — covers the status
   distribution aggregation.

Revision ID: a7b8c9d0e1f2
Revises: f4a5b6c7d8e9
Create Date: 2026-06-13 16:00:00.000000
"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f4a5b6c7d8e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add composite indexes for audit log and communication aggregations."""

    # Index for audit_log aggregation queries: GROUP BY day, filter by
    # tenant, date range, action, actor, materia.
    op.create_index(
        "ix_audit_log_aggregation",
        "audit_log",
        ["tenant_id", "fecha_hora", "accion", "actor_id", "materia_id"],
    )

    # Index for communication status distribution queries: GROUP BY
    # estado, enviado_por, materia_id.
    op.create_index(
        "ix_comunicacion_status_dist",
        "comunicacion",
        ["tenant_id", "estado", "enviado_por", "materia_id"],
    )


def downgrade() -> None:
    """Drop the composite indexes."""
    op.drop_index("ix_comunicacion_status_dist", table_name="comunicacion")
    op.drop_index("ix_audit_log_aggregation", table_name="audit_log")
