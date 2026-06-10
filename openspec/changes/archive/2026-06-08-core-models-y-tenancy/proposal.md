## Why

C-01 sentó el esqueleto del backend (FastAPI, engine async, health check, logging, Docker). Sin embargo, el sistema todavía no tiene **ningún concepto de Tenant**, que es la raíz de todo el modelo de datos y la base del aislamiento multi-tenant. Sin un modelo de Tenant y un repositorio genérico que escope por defecto por `tenant_id`, no se puede construir ninguna funcionalidad de dominio (usuarios, materias, calificaciones) con las garantías de seguridad que exige el producto: un query sin scope de tenant debe fallar en code review (ADR-002). Además, los datos sensibles (PII como DNI, CUIL, CBU, email) deben poder cifrarse en reposo — no hay ninguna capa de cifrado implementada aún.

Este change construye los **cimientos del dominio**: la entidad raíz (Tenant), el mixin base que toda entidad heredará, el repositorio genérico con tenant scope obligatorio, el helper de cifrado AES-256, y la primera migración de base de datos. Todo lo que sigue (C-03 usuarios, C-04 RBAC, C-06 estructura académica) se apoya sobre estas bases.

## What Changes

- **Modelo Tenant**: nueva entidad ORM `Tenant` con `id` (UUID), `name`, `slug` (único), `settings` (JSONB para configuración por tenant), `is_active`, y timestamps de auditoría (`created_at`, `updated_at`, `deleted_at`).
- **Base Mixin `TimeStampedMixin`**: mixin SQLAlchemy 2.0 que provee `id` (UUID PK), `tenant_id` (FK → Tenant, nullable solo para Tenant), `created_at`, `updated_at` (auto-actualizado), `deleted_at` (soft delete). Toda entidad del dominio heredará de este mixin.
- **Soft delete obligatorio**: todas las queries de lectura filtran `deleted_at IS NULL` por defecto vía el repositorio base. No existe hard delete en ningún repository.
- **Repositorio genérico `BaseRepository`**: clase abstracta con session injection, `_apply_tenant_scope()` que fuerza el filtro por `tenant_id` en cada query, y CRUD base (`get`, `get_many`, `create`, `update`, `soft_delete`). Los repositorios concretos heredan de esta clase. Un query sin scope de tenant es un bug.
- **Repositorio concreto `TenantRepository`**: hereda de `BaseRepository`, gestiona operaciones CRUD de Tenant.
- **Helper de cifrado AES-256** en `core/security.py` (reemplaza el placeholder de C-01): `encrypt_value()` y `decrypt_value()` usando `cryptography` (Fernet simétrico). La clave se obtiene de `ENCRYPTION_KEY` (32 chars, ya validada en Settings).
- **Alembic migration 001**: creación de la tabla `tenant`.
- **Actualización del placeholder en `core/tenancy.py`**: se implementa la resolución del tenant activo (sin JWT todavía — eso es C-03). Por ahora expone un hook para inyectar `tenant_id` vía dependency.
- **Tests**: multi-tenant isolation (tenant A no puede ver datos de tenant B), soft delete (no se devuelve un registro eliminado salvo que se pida explícitamente), encryption round-trip, mixin timestamps.

## Capabilities

### New Capabilities
- `tenant-model`: entidad Tenant ORM con su repositorio concreto, slug único por tenant y settings JSONB para configuración.
- `base-mixin`: mixin SQLAlchemy 2.0 con UUID PK, tenant FK, timestamps y soft delete. Base declarativa de todas las entidades del dominio.
- `base-repository`: repositorio genérico abstracto con tenant scope obligatorio, CRUD base y soft delete. Patrón para todos los repositorios del sistema.
- `encryption`: helper de cifrado AES-256 simétrico para PII en reposo. Funciones `encrypt_value` / `decrypt_value` con validación de clave y manejo de errores.
- `migration-001-tenant`: migración Alembic 001 que crea la tabla `tenant`.

### Modified Capabilities
- *(Ninguna — C-02 es el primer change de dominio)*

## Impact

- **Backend**: se agregan archivos en `app/models/` (tenant.py, mixins.py), `app/repositories/` (base.py, tenant.py), se actualiza `app/core/security.py` (de placeholder a implementación real) y `app/core/tenancy.py` (de placeholder a implementación parcial).
- **Base de datos**: primera migración Alembic — crea la tabla `tenant`.
- **Dependencias**: se agrega `cryptography` a `pyproject.toml`.
- **Tests**: nueva suite en `tests/` para modelos, repositorios, cifrado y aislamiento multi-tenant.
- **Arquitectura**: establece el patrón que TODO repositorio debe seguir. Cualquier futuro repositorio que no herede de `BaseRepository` o que no filtre por `tenant_id` será un bug.
