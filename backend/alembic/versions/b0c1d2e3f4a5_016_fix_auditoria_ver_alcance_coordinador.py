"""016_fix_auditoria_ver_alcance_coordinador

Changes `auditoria:ver` alcance for COORDINADOR from ``propio`` to ``global``.

Reason: The ``auditoria:ver`` permission is used for dashboard/aggregation
endpoints (acciones-por-dia, estado-comunicaciones, interacciones,
ultimas-acciones) which have no single resource to check ownership against.
Data-level scope filtering (COORDINADOR only sees their own materias) is
handled at the service layer via Asignacion subquery (C-19 design D6), not
by the ``ownership_check`` middleware mechanism.

Revision ID: b0c1d2e3f4a5
Revises: a7b8c9d0e1f2
Create Date: 2026-06-13 16:30:00.000000
"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b0c1d2e3f4a5"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Update COORDINADOR auditoria:ver alcance from propio → global."""
    op.execute(
        """
        UPDATE rol_permiso
        SET alcance = 'global'
        WHERE rol_id = (SELECT id FROM rol WHERE nombre = 'COORDINADOR')
          AND permiso_id = (SELECT id FROM permiso WHERE codigo = 'auditoria:ver')
        """
    )


def downgrade() -> None:
    """Revert COORDINADOR auditoria:ver alcance from global → propio."""
    op.execute(
        """
        UPDATE rol_permiso
        SET alcance = 'propio'
        WHERE rol_id = (SELECT id FROM rol WHERE nombre = 'COORDINADOR')
          AND permiso_id = (SELECT id FROM permiso WHERE codigo = 'auditoria:ver')
        """
    )
