"""Service layer — business logic for activia-trace.

Each service encapsulates the business rules for a domain aggregate.
Services receive a DB session and tenant_id, and delegate data access
to repositories.
"""

from app.services.asignacion_service import AsignacionService
from app.services.audit_service import (
    AUDIT_ANALISIS_CONSULTAR,
    AUDIT_ASIGNACION_MODIFICAR,
    AUDIT_CALIFICACIONES_IMPORTAR,
    AUDIT_COMUNICACION_ENVIAR,
    AUDIT_IMPERSONACION_FINALIZAR,
    AUDIT_IMPERSONACION_INICIAR,
    AUDIT_LIQUIDACION_CERRAR,
    AUDIT_PADRON_CARGAR,
    audit,
)
from app.services.calificacion_service import CalificacionService
from app.services.carrera_service import CarreraService
from app.services.cohorte_service import CohorteService
from app.services.import_service import ImportService
from app.services.materia_service import MateriaService
from app.services.permiso_service import (
    check_permission,
    resolve_effective_permissions,
)
from app.services.umbral_service import UmbralService
from app.services.usuario_service import UsuarioService

__all__ = [
    "AsignacionService",
    "CalificacionService",
    "CarreraService",
    "CohorteService",
    "ImportService",
    "MateriaService",
    "UmbralService",
    "UsuarioService",
    "check_permission",
    "resolve_effective_permissions",
    "audit",
    "AUDIT_ANALISIS_CONSULTAR",
    "AUDIT_CALIFICACIONES_IMPORTAR",
    "AUDIT_PADRON_CARGAR",
    "AUDIT_COMUNICACION_ENVIAR",
    "AUDIT_ASIGNACION_MODIFICAR",
    "AUDIT_LIQUIDACION_CERRAR",
    "AUDIT_IMPERSONACION_INICIAR",
    "AUDIT_IMPERSONACION_FINALIZAR",
]
