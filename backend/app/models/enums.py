"""Shared enumerations for domain models.

``EstadoEntidad`` is used by Carrera, Cohorte, and Materia to represent
the active/inactive state of academic catalogue entities.
``EstadoComunicacion`` is used by the Comunicacion model.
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


class EstadoComunicacion(str, enum.Enum):
    """Business state of a communication dispatch.

    ``PENDIENTE`` — queued, not yet dispatched.
    ``ENVIANDO`` — worker picked up, in progress.
    ``ENVIADO`` — successful delivery.
    ``ERROR`` — delivery failed.
    ``CANCELADO`` — cancelled before dispatch.
    """

    PENDIENTE = "Pendiente"
    ENVIANDO = "Enviando"
    ENVIADO = "Enviado"
    ERROR = "Error"
    CANCELADO = "Cancelado"


__all__ = [
    "EstadoEntidad",
    "EstadoUsuario",
    "EstadoComunicacion",
]
