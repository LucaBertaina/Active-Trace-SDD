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
    AUDIT_FACTURA_CAMBIAR_ESTADO,
    AUDIT_FECHA_ACADEMICA_CREAR,
    AUDIT_GUARDIA_CREAR,
    AUDIT_IMPERSONACION_FINALIZAR,
    AUDIT_IMPERSONACION_INICIAR,
    AUDIT_LIQUIDACION_CALCULAR,
    AUDIT_LIQUIDACION_CERRAR,
    AUDIT_PADRON_CARGAR,
    AUDIT_PROGRAMA_MATERIA_CREAR,
    AUDIT_SALARIO_BASE_CREAR,
    AUDIT_SALARIO_BASE_MODIFICAR,
    AUDIT_SALARIO_PLUS_CREAR,
    AUDIT_SALARIO_PLUS_MODIFICAR,
    audit,
)
from app.services.calculo_liquidacion import (
    ComisionData,
    DocenteInput,
    LiquidacionDocenteResult,
    MateriaGrupoInput,
    PreviewKPI,
    SalarioBaseInput,
    SalarioPlusInput,
    calcular_liquidacion_docente,
    calcular_preview_completo,
)
from app.services.calificacion_service import CalificacionService
from app.services.evaluacion_service import EvaluacionService
from app.services.factura_service import FacturaService
from app.services.fecha_academica_service import FechaAcademicaService
from app.services.carrera_service import CarreraService
from app.services.cohorte_service import CohorteService
from app.services.encuentro_service import EncuentroService
from app.services.guardia_service import GuardiaService
from app.services.import_service import ImportService
from app.services.liquidacion_service import LiquidacionService
from app.services.materia_service import MateriaService
from app.services.programa_materia_service import ProgramaMateriaService
from app.services.permiso_service import (
    check_permission,
    resolve_effective_permissions,
)
from app.services.salario_service import SalarioService
from app.services.umbral_service import UmbralService
from app.services.usuario_service import UsuarioService

__all__ = [
    "AsignacionService",
    "AuditoriaService",
    "CalificacionService",
    "CarreraService",
    "CohorteService",
    "ComisionData",
    "DocenteInput",
    "EncuentroService",
    "EvaluacionService",
    "FacturaService",
    "FechaAcademicaService",
    "GuardiaService",
    "ImportService",
    "LiquidacionDocenteResult",
    "LiquidacionService",
    "MateriaGrupoInput",
    "MateriaService",
    "PreviewKPI",
    "ProgramaMateriaService",
    "SalarioBaseInput",
    "SalarioPlusInput",
    "SalarioService",
    "UmbralService",
    "UsuarioService",
    "calcular_liquidacion_docente",
    "calcular_preview_completo",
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
    "AUDIT_FACTURA_CAMBIAR_ESTADO",
    "AUDIT_FECHA_ACADEMICA_CREAR",
    "AUDIT_GUARDIA_CREAR",
    "AUDIT_IMPERSONACION_FINALIZAR",
    "AUDIT_IMPERSONACION_INICIAR",
    "AUDIT_LIQUIDACION_CALCULAR",
    "AUDIT_LIQUIDACION_CERRAR",
    "AUDIT_PADRON_CARGAR",
    "AUDIT_PROGRAMA_MATERIA_CREAR",
    "AUDIT_SALARIO_BASE_CREAR",
    "AUDIT_SALARIO_BASE_MODIFICAR",
    "AUDIT_SALARIO_PLUS_CREAR",
    "AUDIT_SALARIO_PLUS_MODIFICAR",
]
