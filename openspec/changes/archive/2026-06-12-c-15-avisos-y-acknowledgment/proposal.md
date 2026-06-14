## Why

El sistema necesita un **tablón de avisos** para que COORDINADOR/ADMIN publiquen comunicaciones urgentes, informativas o críticas dirigidas a audiencias específicas (global, por materia, por cohorte, por rol). A diferencia del módulo de comunicaciones salientes (que gestiona emails transaccionales con cola de aprobación), los avisos son mensajes internos que los usuarios ven dentro del sistema y, en los casos críticos, deben **confirmar su lectura** (acknowledgment). Esto es necesario para cumplir con trazabilidad de comunicaciones institucionales obligatorias.

Las entidades `Aviso` y `AcknowledgmentAviso` ya están modeladas en la KB (E13) y los permisos `avisos:publicar` y `avisos:confirmar` ya están seedeados desde la migración 003. Lo que falta es la implementación completa: modelos ORM, repository, service, visibility filtering, acknowledgment, API REST y migración.

## What Changes

- Crear modelos ORM `Aviso` y `AcknowledgmentAviso` con `TenantScopedMixin`, `TimeStampedMixin`, soft-delete y UUID PK
- Agregar enums `AlcanceAviso` (Global, PorMateria, PorCohorte, PorRol) y `SeveridadAviso` (Info, Advertencia, Crítico) en `app/models/enums.py`
- Crear repository `AvisoRepository` con operaciones CRUD, filtros por tenant y consulta de visibilidad por usuario
- Crear service `AvisoService` con lógica de publicación, visibilidad segmentada y acknowledgment
- Crear API REST con permisos `avisos:publicar` (POST/PUT/DELETE) y `avisos:confirmar` (POST confirmar lectura)
- Endpoints públicos para listar avisos visibles según el rol, alcance y contexto del usuario autenticado
- Agregar constantes de auditoría `AUDIT_AVISO_PUBLICAR` y `AUDIT_AVISO_CONFIRMAR`
- Crear migración Alembic 012 (revises: `8724d736fd08`) con tablas `aviso` y `acknowledgment_aviso`
- **BREAKING**: Ninguno — módulo completamente nuevo, sin cambios a tablas existentes

## Capabilities

### New Capabilities

- `aviso-model`: Modelos ORM `Aviso` y `AcknowledgmentAviso`, enums `AlcanceAviso` y `SeveridadAviso`, constantes de auditoría, migración Alembic 012
- `aviso-repository`: Repositorio `AvisoRepository` con CRUD tenant-scoped, filtros por alcance/contexto/vigencia, consulta de visibilidad por usuario
- `aviso-service`: Servicio `AvisoService` con lógica de publicación, validación de ventana de vigencia (RN-18), segmentación de audiencia (RN-20) y acknowledgment (RN-19)
- `aviso-api`: Endpoints REST para publicar, listar, ver, actualizar, eliminar avisos y confirmar lectura

### Modified Capabilities

- _(ninguna — no se modifican specs existentes)_

## Impact

- **Backend**: Nuevos archivos en `app/models/`, `app/repositories/`, `app/services/`, `app/schemas/`, `app/api/v1/routers/`
- **Enums**: Se agregan `AlcanceAviso` y `SeveridadAviso` a `app/models/enums.py`
- **Audit**: Se agregan constantes `AUDIT_AVISO_PUBLICAR` y `AUDIT_AVISO_CONFIRMAR` a `app/services/audit_service.py`
- **DB**: Migración 012 crea tablas `aviso` y `acknowledgment_aviso`
- **Frontend**: Fuera de scope en este change (se implementa en change futuro de frontend)
