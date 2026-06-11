"""Repository layer — data access with multi-tenant isolation.

Every repository inherits from ``BaseRepository`` which enforces:
- Tenant-scoped queries by default.
- Soft delete (no hard delete).
"""

from app.repositories.asignacion_repository import AsignacionRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.base import BaseRepository
from app.repositories.calificacion_repository import CalificacionRepository
from app.repositories.carrera_repository import CarreraRepository
from app.repositories.cohorte_repository import CohorteRepository
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.materia_repository import MateriaRepository
from app.repositories.permiso_repository import PermisoRepository
from app.repositories.recovery_token_repository import RecoveryTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.rol_permiso_repository import RolPermisoRepository
from app.repositories.rol_repository import RolRepository
from app.repositories.tenant import TenantRepository
from app.repositories.umbral_materia_repository import UmbralMateriaRepository
from app.repositories.user_repository import UserRepository
from app.repositories.version_padron_repository import VersionPadronRepository

__all__ = [
    "AsignacionRepository",
    "AuditLogRepository",
    "BaseRepository",
    "CalificacionRepository",
    "CarreraRepository",
    "CohorteRepository",
    "EntradaPadronRepository",
    "MateriaRepository",
    "PermisoRepository",
    "RecoveryTokenRepository",
    "RefreshTokenRepository",
    "RolPermisoRepository",
    "RolRepository",
    "TenantRepository",
    "UmbralMateriaRepository",
    "UserRepository",
    "VersionPadronRepository",
]
