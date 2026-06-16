"""Repository layer — data access with multi-tenant isolation.

Every repository inherits from ``BaseRepository`` which enforces:
- Tenant-scoped queries by default.
- Soft delete (no hard delete).
"""

from app.repositories.asignacion_repository import AsignacionRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.aviso_repository import AvisoRepository
from app.repositories.base import BaseRepository
from app.repositories.calificacion_repository import CalificacionRepository
from app.repositories.carrera_repository import CarreraRepository
from app.repositories.cohorte_repository import CohorteRepository
from app.repositories.factura_repository import FacturaRepository
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.evaluacion_repository import EvaluacionRepository
from app.repositories.fecha_academica_repository import FechaAcademicaRepository
from app.repositories.guardia_repository import GuardiaRepository
from app.repositories.liquidacion_repository import LiquidacionRepository
from app.repositories.padron_coloquio_repository import PadronColoquioRepository
from app.repositories.instancia_encuentro_repository import InstanciaEncuentroRepository
from app.repositories.reserva_evaluacion_repository import ReservaEvaluacionRepository
from app.repositories.resultado_evaluacion_repository import ResultadoEvaluacionRepository
from app.repositories.turno_evaluacion_repository import TurnoEvaluacionRepository
from app.repositories.materia_repository import MateriaRepository
from app.repositories.permiso_repository import PermisoRepository
from app.repositories.programa_materia_repository import ProgramaMateriaRepository
from app.repositories.recovery_token_repository import RecoveryTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.rol_permiso_repository import RolPermisoRepository
from app.repositories.rol_repository import RolRepository
from app.repositories.salario_base_repository import SalarioBaseRepository
from app.repositories.salario_plus_repository import SalarioPlusRepository
from app.repositories.slot_encuentro_repository import SlotEncuentroRepository
from app.repositories.tenant import TenantRepository
from app.repositories.umbral_materia_repository import UmbralMateriaRepository
from app.repositories.user_repository import UserRepository
from app.repositories.version_padron_repository import VersionPadronRepository

__all__ = [
    "AsignacionRepository",
    "AuditLogRepository",
    "AvisoRepository",
    "BaseRepository",
    "CalificacionRepository",
    "CarreraRepository",
    "CohorteRepository",
    "EntradaPadronRepository",
    "EvaluacionRepository",
    "FacturaRepository",
    "FechaAcademicaRepository",
    "GuardiaRepository",
    "InstanciaEncuentroRepository",
    "LiquidacionRepository",
    "PadronColoquioRepository",
    "MateriaRepository",
    "PermisoRepository",
    "ProgramaMateriaRepository",
    "RecoveryTokenRepository",
    "RefreshTokenRepository",
    "RolPermisoRepository",
    "ReservaEvaluacionRepository",
    "ResultadoEvaluacionRepository",
    "RolRepository",
    "SalarioBaseRepository",
    "SalarioPlusRepository",
    "SlotEncuentroRepository",
    "TenantRepository",
    "TurnoEvaluacionRepository",
    "UmbralMateriaRepository",
    "UserRepository",
    "VersionPadronRepository",
]
