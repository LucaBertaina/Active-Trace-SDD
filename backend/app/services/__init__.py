"""Service layer — business logic for activia-trace.

Each service encapsulates the business rules for a domain aggregate.
Services receive a DB session and tenant_id, and delegate data access
to repositories.
"""

from app.services.asignacion_service import AsignacionService
from app.services.auditoria_service import AuditoriaService
from app.services.audit_service import (
    AUDIT_ANALISIS_CONSULTAR,
    AUDIT_ASIGNACION_MODIFICAR,
    AUDIT_CALIFICACIONES_IMPORTAR,
    AUDIT_COLOQUIO_CONVOCATORIA_CREAR,
    AUDIT_COLOQUIO_RESERVA_CANCELAR,
    AUDIT_COLOQUIO_RESERVA_CREAR,
    AUDIT_COLOQUIO_RESULTADO_REGISTRAR,
    AUDIT_COMUNICACION_ENVIAR,
    AUDIT_ENCUENTRO_EXPORTAR_HTML,
    AUDIT_ENCUENTRO_INSTANCIA_MODIFICAR,
    AUDIT_ENCUENTRO_SLOT_CREAR,
    AUDIT_FECHA_ACADEMICA_CREAR,
    AUDIT_GUARDIA_CREAR,
    AUDIT_IMPERSONACION_FINALIZAR,
    AUDIT_IMPERSONACION_INICIAR,
    AUDIT_LIQUIDACION_CERRAR,
    AUDIT_PADRON_CARGAR,
    AUDIT_PROGRAMA_MATERIA_CREAR,
    audit,
)
from app.services.calificacion_service import CalificacionService
from app.services.evaluacion_service import EvaluacionService
from app.services.fecha_academica_service import FechaAcademicaService
from app.services.carrera_service import CarreraService
from app.services.cohorte_service import CohorteService
from app.services.encuentro_service import EncuentroService
from app.services.guardia_service import GuardiaService
from app.services.import_service import ImportService
from app.services.materia_service import MateriaService
from app.services.programa_materia_service import ProgramaMateriaService
from app.services.permiso_service import (
    check_permission,
    resolve_effective_permissions,
)
from app.services.umbral_service import UmbralService
from app.services.usuario_service import UsuarioService

__all__ = [
    "AsignacionService",
    "AuditoriaService",
    "CalificacionService",
    "CarreraService",
    "CohorteService",
    "EncuentroService",
    "EvaluacionService",
    "FechaAcademicaService",
    "GuardiaService",
    "ImportService",
    "MateriaService",
    "ProgramaMateriaService",
    "UmbralService",
    "UsuarioService",
    "check_permission",
    "resolve_effective_permissions",
    "audit",
    "AUDIT_ANALISIS_CONSULTAR",
    "AUDIT_ASIGNACION_MODIFICAR",
    "AUDIT_CALIFICACIONES_IMPORTAR",
    "AUDIT_COLOQUIO_CONVOCATORIA_CREAR",
    "AUDIT_COLOQUIO_RESERVA_CANCELAR",
    "AUDIT_COLOQUIO_RESERVA_CREAR",
    "AUDIT_COLOQUIO_RESULTADO_REGISTRAR",
    "AUDIT_COMUNICACION_ENVIAR",
    "AUDIT_ENCUENTRO_EXPORTAR_HTML",
    "AUDIT_ENCUENTRO_INSTANCIA_MODIFICAR",
    "AUDIT_ENCUENTRO_SLOT_CREAR",
    "AUDIT_FECHA_ACADEMICA_CREAR",
    "AUDIT_GUARDIA_CREAR",
    "AUDIT_IMPERSONACION_FINALIZAR",
    "AUDIT_IMPERSONACION_INICIAR",
    "AUDIT_LIQUIDACION_CERRAR",
    "AUDIT_PADRON_CARGAR",
    "AUDIT_PROGRAMA_MATERIA_CREAR",
]
