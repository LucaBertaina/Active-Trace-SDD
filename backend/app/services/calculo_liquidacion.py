"""Pure calculation logic for liquidaciones — NO database dependencies.

This module implements the core business rules:
- **RN-21**: Total = Base(rol vigente) + Σ(Plus × N_comisiones)
- **RN-33**: Plus accumulates per comision (no cap in MVP)
- **RN-34**: Materia without ``grupo_plus`` contributes no plus
- **RN-35**: ``facturador=true`` → ``excluido_por_factura=true``, total=0
- **RN-36**: NEXO role → ``es_nexo=true``, still summed in total

All functions are pure — they receive inputs and return outputs with zero
side effects. This makes them fully unit-testable without a database.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID


# ══════════════════════════════════════════════════════════════════════════════
# Input data types
# ══════════════════════════════════════════════════════════════════════════════


@dataclass
class ComisionData:
    """A single comision from an Asignacion.

    Attributes:
        materia_id: UUID of the materia this comision belongs to.
    """

    materia_id: UUID


@dataclass
class DocenteInput:
    """Input data for calculating one docente's liquidacion.

    Attributes:
        usuario_id: UUID of the docente.
        rol: Role name used for base+plus lookup (e.g. ``"PROFESOR"``).
        es_nexo: Whether this docente has NEXO role.
        facturador: Whether ``Usuario.facturador == true``.
        comisiones: List of comision assignments.
    """

    usuario_id: UUID
    rol: str
    es_nexo: bool
    facturador: bool
    comisiones: list[ComisionData] = field(default_factory=list)


@dataclass
class SalarioBaseInput:
    """Vigente base salary data for a role."""

    monto: Decimal


@dataclass
class SalarioPlusInput:
    """Vigente plus salary data for a grupo+rol combination.

    Attributes:
        grupo: Group key (e.g. ``"LABORATORIO"``).
        monto: Amount per comision.
    """

    grupo: str
    monto: Decimal


@dataclass
class MateriaGrupoInput:
    """Materia's grupo_plus mapping.

    Attributes:
        grupo_plus: Group key or ``None`` if the materia has no plus group.
    """

    grupo_plus: str | None


# ══════════════════════════════════════════════════════════════════════════════
# Output data types
# ══════════════════════════════════════════════════════════════════════════════


@dataclass
class LiquidacionDocenteResult:
    """Result of calculating a single docente's liquidacion.

    Attributes:
        usuario_id: UUID of the docente.
        rol: Denormalized role used in calculation.
        comisiones_detalle: JSONB-compatible list of comision details.
        monto_base: Base salary amount used.
        monto_plus: Total plus amount from all comisiones.
        total: ``monto_base + monto_plus`` (0 if ``excluido_por_factura``).
        es_nexo: Whether this docente has NEXO role.
        excluido_por_factura: Whether excluded due to facturador flag.
    """

    usuario_id: UUID
    rol: str
    comisiones_detalle: list[dict] = field(default_factory=list)
    monto_base: Decimal = Decimal("0")
    monto_plus: Decimal = Decimal("0")
    total: Decimal = Decimal("0")
    es_nexo: bool = False
    excluido_por_factura: bool = False


@dataclass
class PreviewKPI:
    """Aggregated KPIs for a liquidacion preview.

    Attributes:
        total_sin_factura: Sum of totals for non-facturante docentes.
        total_con_factura: Sum of totals for facturante docentes (always 0).
        cantidad_docentes: Total number of docentes in the calculation.
        cantidad_nexos: Number of docentes with NEXO role.
        cantidad_excluidos_por_factura: Number of docentes excluded by factura.
    """

    total_sin_factura: Decimal = Decimal("0")
    total_con_factura: Decimal = Decimal("0")
    cantidad_docentes: int = 0
    cantidad_nexos: int = 0
    cantidad_excluidos_por_factura: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# Calculation functions
# ══════════════════════════════════════════════════════════════════════════════


def calcular_liquidacion_docente(
    docente: DocenteInput,
    salario_base: SalarioBaseInput | None,
    plus_por_grupo: dict[str, list[SalarioPlusInput]],
    materias: dict[UUID, MateriaGrupoInput],
) -> LiquidacionDocenteResult:
    """Calculate one docente's liquidacion.

    RN-35: If ``facturador`` is True, the docente is excluded from Base+Plus
    calculation — total is 0 and ``excluido_por_factura`` is True.

    RN-36: If the docente has NEXO role, ``es_nexo`` is True but the docente
    is still summed in the total (unless facturador).

    RN-21/RN-33/RN-34: For each comision, look up the materia's ``grupo_plus``.
    If it exists and a matching SalarioPlus is vigente, accumulate the amount.
    Materias without ``grupo_plus`` contribute no plus.

    Args:
        docente: The docente's input data.
        salario_base: Vigente SalarioBase for this docente's rol, or None.
        plus_por_grupo: Dict mapping grupo key → list of vigente SalarioPlus.
        materias: Dict mapping materia_id → MateriaGrupoInput.

    Returns:
        A ``LiquidacionDocenteResult`` with all fields computed.
    """
    # ── RN-35: Facturante exclusion ────────────────────────────────────
    if docente.facturador:
        return LiquidacionDocenteResult(
            usuario_id=docente.usuario_id,
            rol=docente.rol,
            comisiones_detalle=[],
            monto_base=Decimal("0"),
            monto_plus=Decimal("0"),
            total=Decimal("0"),
            es_nexo=docente.es_nexo,
            excluido_por_factura=True,
        )

    # ── RN-21: Base salary ─────────────────────────────────────────────
    monto_base = salario_base.monto if salario_base else Decimal("0")

    # ── RN-33/RN-34: Plus calculation per comision ─────────────────────
    monto_plus = Decimal("0")
    comisiones_detalle: list[dict] = []

    for comision in docente.comisiones:
        materia = materias.get(comision.materia_id)
        if materia is None or materia.grupo_plus is None:
            # RN-34: No grupo_plus → no plus contribution
            continue

        grupo_key = materia.grupo_plus
        plus_list = plus_por_grupo.get(grupo_key, [])

        for plus in plus_list:
            monto_plus += plus.monto
            comisiones_detalle.append({
                "materia_id": str(comision.materia_id),
                "grupo_plus": grupo_key,
                "monto_plus": float(plus.monto),
            })

    total = monto_base + monto_plus

    return LiquidacionDocenteResult(
        usuario_id=docente.usuario_id,
        rol=docente.rol,
        comisiones_detalle=comisiones_detalle,
        monto_base=monto_base,
        monto_plus=monto_plus,
        total=total,
        es_nexo=docente.es_nexo,
        excluido_por_factura=False,
    )


def _build_plus_por_grupo(
    docente_rol: str,
    plus_por_grupo_rol: dict[tuple[str, str], list[SalarioPlusInput]],
) -> dict[str, list[SalarioPlusInput]]:
    """Filter plus data to only include records matching *docente_rol*.

    Args:
        docente_rol: The docente's role name.
        plus_por_grupo_rol: All plus data keyed by ``(grupo, rol)``.

    Returns:
        Dict mapping ``grupo`` → list of ``SalarioPlusInput`` that belong
        to the docente's role.
    """
    from collections import defaultdict

    result: dict[str, list[SalarioPlusInput]] = defaultdict(list)
    for (grupo, rol), plus_list in plus_por_grupo_rol.items():
        if rol == docente_rol:
            result[grupo].extend(plus_list)
    return dict(result)


def calcular_preview_completo(
    docentes: list[DocenteInput],
    salarios_base: dict[str, SalarioBaseInput],
    plus_por_grupo_rol: dict[tuple[str, str], list[SalarioPlusInput]],
    materias: dict[UUID, MateriaGrupoInput],
) -> tuple[list[LiquidacionDocenteResult], PreviewKPI]:
    """Calculate preview for all docentes in a cohorte.

    This is the main entry point for the preview and persist operations.
    The service fetches all required data and passes it to this pure function.

    Each docente is calculated with only the plus amounts that match their
    role — a PROFESOR does not receive TUTOR's plus amounts.

    Args:
        docentes: List of all docentes to calculate.
        salarios_base: Dict mapping ``rol`` → ``SalarioBaseInput``.
        plus_por_grupo_rol: Dict mapping ``(grupo, rol)`` → list of vigente
            ``SalarioPlusInput``.
        materias: Dict mapping ``materia_id`` → ``MateriaGrupoInput``.

    Returns:
        Tuple of ``(results, kpis)`` where ``results`` is the list of
        ``LiquidacionDocenteResult`` per docente, and ``kpis`` contains
        the aggregated totals.
    """
    results: list[LiquidacionDocenteResult] = []
    total_sin_factura = Decimal("0")
    total_con_factura = Decimal("0")
    cantidad_nexos = 0
    cantidad_excluidos = 0

    for docente in docentes:
        # Build per-docente plus_por_grupo filtered by their role
        plus_por_grupo = _build_plus_por_grupo(docente.rol, plus_por_grupo_rol)
        base = salarios_base.get(docente.rol)

        result = calcular_liquidacion_docente(
            docente=docente,
            salario_base=base,
            plus_por_grupo=plus_por_grupo,
            materias=materias,
        )
        results.append(result)

        if result.es_nexo:
            cantidad_nexos += 1
        if result.excluido_por_factura:
            cantidad_excluidos += 1
            total_con_factura += result.total
        else:
            total_sin_factura += result.total

    kpi = PreviewKPI(
        total_sin_factura=total_sin_factura,
        total_con_factura=total_con_factura,
        cantidad_docentes=len(docentes),
        cantidad_nexos=cantidad_nexos,
        cantidad_excluidos_por_factura=cantidad_excluidos,
    )

    return results, kpi


__all__ = [
    "calcular_liquidacion_docente",
    "calcular_preview_completo",
    "ComisionData",
    "DocenteInput",
    "LiquidacionDocenteResult",
    "MateriaGrupoInput",
    "PreviewKPI",
    "SalarioBaseInput",
    "SalarioPlusInput",
]
