"""Shared enumerations for domain models.

``EstadoEntidad`` is used by Carrera, Cohorte, and Materia to represent
the active/inactive state of academic catalogue entities.
"""

from __future__ import annotations

import enum


class EstadoEntidad(str, enum.Enum):
    """Business state of a catalogue entity.

    ``ACTIVA`` — entity is active and usable in the system.
    ``INACTIVA`` — entity has been deactivated (logical deletion).
    """

    ACTIVA = "ACTIVA"
    INACTIVA = "INACTIVA"


class EstadoUsuario(str, enum.Enum):
    """Business state of a user account.

    ``ACTIVO`` — user is active and can log in.
    ``INACTIVO`` — user has been deactivated (cannot log in).
    """

    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"


__all__ = [
    "EstadoEntidad",
    "EstadoUsuario",
]
