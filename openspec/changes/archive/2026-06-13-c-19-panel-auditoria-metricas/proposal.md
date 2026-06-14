## Why

Actualmente el sistema registra cada acción significativa en el log de auditoría (C-05, `AuditLog` append-only) y expone una consulta paginada vía `GET /api/v1/audit-log`, pero no ofrece **visibilidad agregada** sobre la actividad del tenant. Los supervisores (COORDINADOR, ADMIN, FINANZAS) no tienen forma de responder preguntas como:

- ¿Qué docentes están usando el sistema y con qué frecuencia?
- ¿Cómo está la salud de las comunicaciones masivas?
- ¿Cuáles son las tendencias de uso semanal?
- ¿Qué acciones se ejecutaron más recientemente?

Este cambio habilita el **Panel de Interacciones del Sistema** (F9.1) y el **Log Completo de Auditoría** (F9.2) de la Épica 9, proporcionando dashboards de uso con métricas agregadas — acciones por día, estado de comunicaciones, interacciones por docente×materia, y un log de últimas acciones configurable — todo ello scoped al tenant y respetando el modelo de permisos (`auditoria:ver`, con scope `(propio)` para COORDINADOR).

## What Changes

- Nueva ruta `/api/v1/auditoria` con 4 endpoints de solo lectura sobre `AuditLog`:
  - `GET /auditoria/acciones-por-dia` — serie temporal de actividad agregada por día.
  - `GET /auditoria/estado-comunicaciones` — distribución de estados de comunicación (Pendiente/Enviando/OK/Fallido/Cancelado) por docente y materia.
  - `GET /auditoria/interacciones` — métricas de uso por docente×materia y tipo de acción.
  - `GET /auditoria/ultimas-acciones` — últimas N entradas del log (default 200, configurable).
- Nuevo permiso `auditoria:ver` para acceder al panel (se suma al `auditoria:consultar` existente).
- Scope `(propio)` para COORDINADOR: filtra resultados a sus materias/docentes asignados.
- El endpoint `GET /api/v1/audit-log` existente se mantiene sin cambios; los nuevos endpoints son consultas agregadas complementarias.
- Solo lectura — no se escribe sobre `AuditLog`.

## Capabilities

### New Capabilities
- `panel-acciones-por-dia`: Serie temporal de actividad agregada por día, con filtros opcionales (fechas, materia, usuario).
- `panel-estado-comunicaciones`: Distribución de estados de comunicación por docente y materia, con filtros.
- `panel-interacciones`: Métricas de uso por docente×materia y tipo de acción (análisis de desempeño, vista previa, importación, envío, limpieza, umbral, etc.).
- `panel-ultimas-acciones`: Log detallado de las últimas N acciones (default 200), con los mismos campos que `audit-log-consulta` más filtro por estado de actividad.
- `permiso-auditoria-ver`: Nuevo permiso `auditoria:ver` para el panel, con scope `(propio)` para COORDINADOR.

### Modified Capabilities
- `audit-log-consulta`: Se extiende el filtrado con `estado_actividad` (activo/inactivo) para el log completo de auditoría (F9.2). No hay cambios en el response schema, solo filtros adicionales.

## Impact

- **Backend — Nuevo**: `app/api/v1/routers/auditoria.py` (router con los 4 endpoints).
- **Backend — Nuevo**: `app/services/auditoria_service.py` (lógica de agregación y filtrado).
- **Backend — Nuevo o extensión**: `app/repositories/audit_log_repository.py` (nuevos métodos: `count_grouped_by_day`, `count_grouped_by_status`, `count_interactions_by_docente_materia`).
- **Backend — Nuevo**: `app/schemas/auditoria.py` (DTOs para respuestas agregadas).
- **Backend — Modificado**: `app/api/v1/routers/__init__.py` (registrar nuevo router).
- **Backend — Modificado**: `app/repositories/audit_log_repository.py` (extender con queries agregadas).
- **Backend — Modificado**: migración Alembic para agregar índices compuestos si son necesarios para performance de agregaciones.
- **Permisos**: se agrega `auditoria:ver` al catálogo de permisos (C-04).
- **Tests**: nuevos tests para cada endpoint agregado, incluyendo scope `(propio)` para COORDINADOR.
- **No impacta**: modelo `AuditLog` existente, router `audit_log.py` existente, infraestructura de comunicaciones. Solo consultas agregadas de solo lectura.
