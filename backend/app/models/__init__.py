"""Domain models for activia-trace.

Exports the core entities and mixins used throughout the application.
"""

from app.models.asignacion import Asignacion
from app.models.audit_log import AuditLog
from app.models.calificacion import Calificacion, OrigenCalificacion
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.comunicacion import Comunicacion
from app.models.enums import EstadoComunicacion, EstadoEntidad, EstadoUsuario
from app.models.materia import Materia
from app.models.mixins import TenantScopedMixin, TimeStampedMixin
from app.models.padron import EntradaPadron, VersionPadron
from app.models.permiso import Permiso
from app.models.recovery_token import RecoveryToken
from app.models.refresh_token import RefreshToken
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso
from app.models.tenant import Tenant
from app.models.umbral_materia import UmbralMateria
from app.models.user import User

__all__ = [
    "Asignacion",
    "AuditLog",
    "Calificacion",
    "Carrera",
    "Cohorte",
    "Comunicacion",
    "EstadoComunicacion",
    "EstadoEntidad",
    "EstadoUsuario",
    "EntradaPadron",
    "Materia",
    "OrigenCalificacion",
    "Tenant",
    "UmbralMateria",
    "User",
    "VersionPadron",
    "RefreshToken",
    "RecoveryToken",
    "Permiso",
    "Rol",
    "RolPermiso",
    "TimeStampedMixin",
    "TenantScopedMixin",
]

