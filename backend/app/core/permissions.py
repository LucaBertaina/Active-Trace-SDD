"""RESERVADO para C-04: RBAC, matriz rol × permiso.

Este módulo será implementado en el change C-04 (RBAC).
Contendrá:
- Matriz de permisos por rol (ALUMNO, TUTOR, PROFESOR, COORDINADOR,
  NEXO, ADMIN, FINANZAS).
- Función ``require_permission(modulo:accion)`` para endpoints.
- Consulta de capacidades de un rol.

.. note::
   Los permisos agregados durante C-08 se listan aquí para que C-04
   los integre en la matriz final.
"""

# ── Permisos agregados en C-08 (Equipos Docentes) ─────────────────────────
# Estos permisos deben ser seedeados en la base de datos como registros
# ``Permiso`` y ``RolPermiso`` cuando C-04 implemente la matriz RBAC.

EQUIPOS_PERMISOS = {
    "equipos:ver": {
        "modulo": "equipos",
        "accion": "ver",
        "descripcion": "Ver equipos docentes (mis-equipos, exportar)",
        "roles": ["PROFESOR", "TUTOR", "NEXO", "COORDINADOR", "ADMIN"],
        "alcance": "global",
    },
    "equipos:asignar": {
        "modulo": "equipos",
        "accion": "asignar",
        "descripcion": "Asignar docentes a equipos (masiva, clonar, vigencia)",
        "roles": ["COORDINADOR", "ADMIN"],
        "alcance": "global",
    },
}
