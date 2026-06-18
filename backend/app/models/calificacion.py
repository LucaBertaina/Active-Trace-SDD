"""Calificacion ORM model — individual student grade record.

A ``Calificacion`` represents a single grade (numeric or textual) for a
student (``EntradaPadron``) in a specific activity within a subject.

Each grade is either:
- **Numeric** (``es_numerica=True``): the ``nota`` field contains a numeric
  string (e.g. ``"75"``, ``"7.5"``) that can be compared against a threshold.
- **Textual** (``es_numerica=False``): the ``nota`` field contains a category
  string (e.g. ``"Aprobado"``, ``"Satisfactorio"``) checked against a list
  of passing values.

The ``aprobado`` computed property determines pass/fail at query time using
the configured threshold or default values — it is NOT stored in the DB.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import TIMESTAMP, Enum as SAEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin

# ── Defaults ─────────────────────────────────────────────────────────────────

DEFAULT_UMBRAL_PCT = 60
DEFAULT_VALORES_APROBATORIOS: list[str] = ["Satisfactorio", "Supera lo esperado"]


class OrigenCalificacion(str, enum.Enum):
    """Source of a grade record.

    ``IMPORTADO`` — bulk-imported from an LMS file / Moodle WS.
    ``MANUAL`` — individually entered by a docente.
    """

    IMPORTADO = "Importado"
    MANUAL = "Manual"


class Calificacion(Base, TimeStampedMixin, TenantScopedMixin):
    """A single grade for a student in a subject activity.

    Attributes:
        materia_id: FK → materia.id — the subject.
        carrera_id: FK → carrera.id (nullable) — academic program context.
        cohorte_id: FK → cohorte.id (nullable) — cohort context.
        entrada_padron_id: FK → entrada_padron.id — the student entry.
        actividad_nombre: Name of the evaluable activity.
        nota: Raw grade value as string (numeric or textual).
        es_numerica: ``True`` if the grade is numeric, ``False`` if textual.
        origen: Source of the grade — ``Importado`` or ``Manual``.
        metadata_: JSONB with import metadata (nullable).
        cargado_por: FK → user.id — who created/imported this grade.
        importado_at: Timestamp of import (nullable for manual entries).
    """

    __tablename__ = "calificacion"

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materia.id"), nullable=False,
    )
    carrera_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carrera.id"), nullable=True, default=None,
    )
    cohorte_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cohorte.id"), nullable=True, default=None,
    )
    entrada_padron_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entrada_padron.id"), nullable=False,
    )
    actividad_nombre: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    nota: Mapped[str] = mapped_column(
        String(50), nullable=False,
    )
    es_numerica: Mapped[bool] = mapped_column(
        nullable=False, default=False,
    )
    origen: Mapped[OrigenCalificacion] = mapped_column(
        SAEnum(
            OrigenCalificacion,
            name="origen_calificacion",
            create_constraint=True,
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        nullable=False,
    )
    metadata_: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=None,
    )
    cargado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    importado_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None,
    )

    def aprobado(
        self,
        umbral: int | None = None,
        valores_aprobatorios: list[str] | None = None,
    ) -> bool:
        """Determine whether this grade is passing.

        Args:
            umbral: Numeric threshold (default ``DEFAULT_UMBRAL_PCT`` = 60).
            valores_aprobatorios: List of passing textual values (default
                ``DEFAULT_VALORES_APROBATORIOS``).

        Returns:
            ``True`` if the grade meets the pass criteria.
        """
        if self.es_numerica:
            threshold = umbral if umbral is not None else DEFAULT_UMBRAL_PCT
            try:
                nota_float = float(self.nota)
            except (ValueError, TypeError):
                return False
            return nota_float >= threshold
        else:
            valid_values = (
                valores_aprobatorios
                if valores_aprobatorios is not None
                else DEFAULT_VALORES_APROBATORIOS
            )
            return self.nota in valid_values

    def __repr__(self) -> str:
        return (
            f"<Calificacion id={self.id} actividad='{self.actividad_nombre}' "
            f"nota='{self.nota}' es_numerica={self.es_numerica}>"
        )


__all__ = [
    "Calificacion",
    "DEFAULT_UMBRAL_PCT",
    "DEFAULT_VALORES_APROBATORIOS",
    "OrigenCalificacion",
]
