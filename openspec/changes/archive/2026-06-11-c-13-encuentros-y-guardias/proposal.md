## Why

Los docentes necesitan planificar y registrar los encuentros sincrónicos (clases virtuales) de sus comisiones — tanto series recurrentes como eventos únicos — y los tutores deben poder registrar las guardias de atención a alumnos. Actualmente no existe un módulo dedicado: la información se gestiona fuera del sistema, sin trazabilidad ni vista consolidada para coordinación.

Este cambio implementa el módulo de **Encuentros y Guardias** (Épica 6), permitiendo a PROFESORES y TUTORES registrar su actividad sincrónica, a COORDINADORES supervisar de forma transversal, y al sistema generar contenido listo para publicar en el LMS.

## What Changes

- **Nuevos modelos** `SlotEncuentro`, `InstanciaEncuentro` y `Guardia` con sus migraciones Alembic.
- **API REST** `/api/v1/encuentros/*` y `/api/v1/guardias/*` con CRUD y operaciones de dominio.
- **Generación automática de instancias**: al crear un slot recurrente, el sistema materializa N instancias según `cant_semanas`.
- **Edición de instancias**: cambiar estado (Programado → Realizado → Cancelado), actualizar meet_url, video_url, comentario.
- **Exportación HTML**: endpoint que genera un bloque HTML con el calendario de encuentros y grabaciones para embeber en el LMS.
- **Registro de guardias**: TUTOR/PROFESOR registra guardias con materia, día, horario, estado y comentarios. COORDINADOR/ADMIN consulta global + export.
- **Permisos**: guards `encuentros:gestionar` y `guardias:registrar` aplicados a los endpoints correspondientes.
- **Auditoría**: registro en AuditLog de acciones significativas (creación de slot, cancelación masiva, exportación, registro de guardia).

## Capabilities

### New Capabilities

- `slot-encuentro`: CRUD de slots de encuentro con dos modos excluyentes — recurrente (dia_semana + hora + fecha_inicio + cant_semanas → genera N instancias) y único (fecha_unica + hora → genera 1 instancia). Guard `encuentros:gestionar`. Filtro por materia.
- `instancia-encuentro`: CRUD de instancias concretas de encuentro. Cambio de estado (Programado → Realizado → Cancelado), actualización de meet_url, video_url y comentario. Vista de instancias por slot o por materia. Guard `encuentros:gestionar`.
- `guardia`: Registro de guardias por TUTOR/PROFESOR (propio) y consulta global + export por COORDINADOR/ADMIN. Guard `guardias:registrar` para escritura. Estados: Pendiente → Realizada | Cancelada.
- `export-encuentros-html`: Generación de bloque HTML formateado con el calendario de encuentros de una materia, con datos de fecha, hora, título, meet_url y video_url. Listo para copiar y embeber en el LMS.

### Modified Capabilities

*(Ninguna — este módulo es nuevo, no modifica capacidades existentes.)*

## Impact

- **Nuevos modelos**: `slot_encuentro`, `instancia_encuentro`, `guardia` → migración Alembic.
- **Nuevos enums**: `DiaSemana`, `EstadoEncuentro`, `EstadoGuardia` en `app/models/enums.py`.
- **Nuevos repositorios**: `slot_encuentro_repository.py`, `instancia_encuentro_repository.py`, `guardia_repository.py`.
- **Nuevos servicios**: `encuentro_service.py`, `guardia_service.py`.
- **Nuevos routers**: `encuentros.py` y `guardias.py` en `backend/app/api/v1/routers/`.
- **Nuevos schemas**: Pydantic v2 para request/response de ambos módulos en `backend/app/schemas/`.
- **Nuevos permisos**: `encuentros:gestionar`, `guardias:registrar` en el catálogo de permisos y en la matriz rol-permiso.
- **Nuevas entradas de auditoría**: códigos de acción `ENCUENTRO_CREAR`, `ENCUENTRO_CANCELAR`, `GUARDIA_REGISTRAR`, etc.
- **Dependencias**: requiere `C-07` (usuarios y asignaciones) para las FKs a `Asignacion` y `Usuario`; requiere `C-06` (estructura académica) para FKs a `Materia`, `Carrera` y `Cohorte`.
