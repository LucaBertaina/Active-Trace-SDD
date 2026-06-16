"""Domain models for activia-trace.

Exports the core entities and mixins used throughout the application.
"""

from app.models.asignacion import Asignacion
from app.models.audit_log import AuditLog
from app.models.calificacion import Calificacion, OrigenCalificacion
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.comunicacion import Comunicacion
from app.models.aviso import AcknowledgmentAviso, Aviso
from app.models.enums import (
    AlcanceAviso,
    DiaSemana,
    EstadoComunicacion,
    EstadoEncuentro,
    EstadoEntidad,
    EstadoFactura,
    EstadoGuardia,
    EstadoLiquidacion,
    EstadoReserva,
    EstadoUsuario,
    SeveridadAviso,
    TipoEvaluacion,
)
from app.models.guardia import Guardia
from app.models.instancia_encuentro import InstanciaEncuentro
from app.models.materia import Materia
from app.models.mixins import TenantScopedMixin, TimeStampedMixin
from app.models.liquidacion import Liquidacion
from app.models.padron import EntradaPadron, VersionPadron
from app.models.permiso import Permiso
from app.models.programa_materia import ProgramaMateria
from app.models.recovery_token import RecoveryToken
from app.models.refresh_token import RefreshToken
from app.models.rol import Rol
from app.models.salario_base import SalarioBase
from app.models.salario_plus import SalarioPlus
from app.models.rol_permiso import RolPermiso
from app.models.slot_encuentro import SlotEncuentro
from app.models.evaluacion import Evaluacion
from app.models.factura import Factura
from app.models.fecha_academica import FechaAcademica
from app.models.hilo_mensaje import HiloMensaje
from app.models.mensaje import Mensaje
from app.models.padron_coloquio import PadronColoquio
from app.models.reserva_evaluacion import ReservaEvaluacion
from app.models.resultado_evaluacion import ResultadoEvaluacion
from app.models.tarea import ComentarioTarea, Tarea
from app.models.tenant import Tenant
from app.models.turno_evaluacion import TurnoEvaluacion
from app.models.umbral_materia import UmbralMateria
from app.models.user import User

__all__ = [
    "AcknowledgmentAviso",
    "AlcanceAviso",
    "Asignacion",
    "AuditLog",
    "Aviso",
    "Calificacion",
    "Carrera",
    "Cohorte",
    "ComentarioTarea",
    "Comunicacion",
    "DiaSemana",
    "EstadoComunicacion",
    "EstadoEncuentro",
    "EstadoEntidad",
    "EstadoFactura",
    "EstadoGuardia",
    "EstadoLiquidacion",
    "EstadoReserva",
    "EstadoUsuario",
    "EntradaPadron",
    "Evaluacion",
    "Factura",
    "FechaAcademica",
    "Guardia",
    "HiloMensaje",
    "InstanciaEncuentro",
    "Liquidacion",
    "Mensaje",
    "Materia",
    "OrigenCalificacion",
    "PadronColoquio",
    "ReservaEvaluacion",
    "ResultadoEvaluacion",
    "SeveridadAviso",
    "SlotEncuentro",
    "Tarea",
    "Tenant",
    "TipoEvaluacion",
    "TurnoEvaluacion",
    "UmbralMateria",
    "User",
    "VersionPadron",
    "RefreshToken",
    "RecoveryToken",
    "Permiso",
    "ProgramaMateria",
    "Rol",
    "RolPermiso",
    "SalarioBase",
    "SalarioPlus",
    "TimeStampedMixin",
    "TenantScopedMixin",
]

