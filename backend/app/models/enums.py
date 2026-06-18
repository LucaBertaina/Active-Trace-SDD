"""Shared enumerations for domain models.

``EstadoEntidad`` is used by Carrera, Cohorte, and Materia to represent
the active/inactive state of academic catalogue entities.
``EstadoComunicacion`` is used by the Comunicacion model.
"""

from __future__ import annotations

import enum


class EstadoTarea(str, enum.Enum):
    """State of an internal task.

    ``PENDIENTE`` — created, not yet started.
    ``EN_PROGRESO`` — assigned user is working on it.
    ``RESUELTA`` — completed/resolved.
    ``CANCELADA`` — cancelled.
    """

    PENDIENTE = "Pendiente"
    EN_PROGRESO = "En progreso"
    RESUELTA = "Resuelta"
    CANCELADA = "Cancelada"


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


class DiaSemana(str, enum.Enum):
    """Days of the week for scheduling encuentros and guardias.

    ``LUNES`` through ``DOMINGO`` — all 7 days.
    """

    LUNES = "Lunes"
    MARTES = "Martes"
    MIERCOLES = "Miercoles"
    JUEVES = "Jueves"
    VIERNES = "Viernes"
    SABADO = "Sabado"
    DOMINGO = "Domingo"


class EstadoEncuentro(str, enum.Enum):
    """State of an encuentro instance.

    ``PROGRAMADO`` — scheduled, not yet held.
    ``REALIZADO`` — held/completed.
    ``CANCELADO`` — cancelled.
    """

    PROGRAMADO = "Programado"
    REALIZADO = "Realizado"
    CANCELADO = "Cancelado"


class EstadoGuardia(str, enum.Enum):
    """State of a guardia record.

    ``PENDIENTE`` — registered, pending completion.
    ``REALIZADA`` — completed.
    ``CANCELADA`` — cancelled.
    """

    PENDIENTE = "Pendiente"
    REALIZADA = "Realizada"
    CANCELADA = "Cancelada"


class TipoEvaluacion(str, enum.Enum):
    """Type of evaluation event.

    ``PARCIAL`` — midterm exam.
    ``TP`` — practical work.
    ``COLOQUIO`` — final colloquium.
    ``RECUPERATORIO`` — retake exam.
    """

    PARCIAL = "Parcial"
    TP = "TP"
    COLOQUIO = "Coloquio"
    RECUPERATORIO = "Recuperatorio"


class EstadoReserva(str, enum.Enum):
    """State of an evaluation slot reservation.

    ``ACTIVA`` — reservation is active (student has claimed the slot).
    ``CANCELADA`` — reservation was cancelled by the student.
    """

    ACTIVA = "Activa"
    CANCELADA = "Cancelada"


class AlcanceAviso(str, enum.Enum):
    """Scope/visibility of a notice (aviso).

    ``GLOBAL`` — visible to all users in the tenant.
    ``POR_MATERIA`` — visible only to users associated with the specified materia.
    ``POR_COHORTE`` — visible only to users associated with the specified cohorte.
    ``POR_ROL`` — visible to users whose role matches ``rol_destino``.
    """

    GLOBAL = "Global"
    POR_MATERIA = "PorMateria"
    POR_COHORTE = "PorCohorte"
    POR_ROL = "PorRol"


class EstadoLiquidacion(str, enum.Enum):
    """State of a liquidacion (payroll settlement) record.

    ``ABIERTA`` — calculated, editable, awaiting review/closure.
    ``CERRADA`` — closed and immutable.
    """

    ABIERTA = "Abierta"
    CERRADA = "Cerrada"


class EstadoFactura(str, enum.Enum):
    """State of a factura (invoice) record.

    ``PENDIENTE`` — registered, awaiting payment.
    ``ABONADA`` — payment completed.
    """

    PENDIENTE = "Pendiente"
    ABONADA = "Abonada"


class SeveridadAviso(str, enum.Enum):
    """Severity level of a notice (aviso).

    ``INFO`` — informative notice.
    ``ADVERTENCIA`` — warning.
    ``CRITICO`` — critical/urgent notice.
    """

    INFO = "Info"
    ADVERTENCIA = "Advertencia"
    CRITICO = "Critico"


def enum_value(enum_cls):
    """Return the list of values for a ``str, enum.Enum`` class.

    SQLAlchemy's ``Enum`` persists Python enum names by default (e.g.,
    ``"IMPORTADO"``), but all our migrations created the DB enum types
    with the *values* (e.g. ``"Importado"``). This callable forces
    ``SAEnum`` to use ``.value`` instead of ``.name``, keeping the
    Python and DB representations consistent.

    Usage::

        SAEnum(MyEnum, name="my_enum", values_callable=enum_value)
    """
    return [m.value for m in enum_cls]


__all__ = [
    "AlcanceAviso",
    "DiaSemana",
    "EstadoComunicacion",
    "EstadoEncuentro",
    "EstadoEntidad",
    "EstadoFactura",
    "EstadoGuardia",
    "EstadoLiquidacion",
    "EstadoReserva",
    "EstadoTarea",
    "EstadoUsuario",
    "SeveridadAviso",
    "TipoEvaluacion",
    "enum_value",
]
