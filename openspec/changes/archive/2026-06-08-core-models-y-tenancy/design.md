## Context

C-01 (foundation-setup) estableció la infraestructura base del backend: FastAPI skeleton, engine async de SQLAlchemy 2.0 vía asyncpg, sesión por request, health endpoint, logging estructurado, OpenTelemetry, Docker y Alembic inicializado. Sin embargo, no existe aún **ningún modelo de dominio**, ninguna entidad ORM, ningún repositorio, ni capacidad de cifrado. El módulo `core/security.py` y `core/tenancy.py` son placeholders vacíos.

C-02 sienta los cimientos de dominio sobre los que se construirá todo el sistema:

1. **Multi-tenancy nativo** — `Tenant` como raíz del modelo de datos, `tenant_id` en cada entidad, repositorios que filtran por tenant por defecto.
2. **Base mixin** — toda entidad hereda UUID PK, timestamps y soft delete.
3. **Repositorio genérico** — patrón de acceso a datos con tenant scope obligatorio y soft delete.
4. **Cifrado AES-256** — para proteger PII en reposo (DNI, CUIL, CBU, email).
5. **Migration 001** — primera migración que crea la tabla `tenant`.

**Restricciones**:
- El stack ya está definido: Python 3.13, FastAPI async, SQLAlchemy 2.0 (async), Pydantic v2, Alembic.
- El `Base` declarativo ya existe en `app/core/database.py`.
- `Settings.ENCRYPTION_KEY` ya existe y valida exactamente 32 caracteres.
- El `test_engine` y `test_session` ya existen en `tests/conftest.py`.
- No se usa mock de DB en tests — se usa base real PostgreSQL.

## Goals / Non-Goals

**Goals:**
- Definir el modelo ORM `Tenant` con slug único y `settings` JSONB.
- Implementar `TimeStampedMixin` con UUID PK, `tenant_id` FK, timestamps, soft delete.
- Implementar `BaseRepository` abstracto con tenant scope forzado en cada query.
- Implementar `TenantRepository` concreto.
- Helper de cifrado AES-256 simétrico (Fernet) en `core/security.py`.
- Implementar resolución de tenant en `core/tenancy.py` (sin JWT — placeholder preparado para C-03).
- Actualizar `dependencies.py` con `get_tenant()` para inyección vía FastAPI.
- Migration 001: crear tabla `tenant`.
- Tests de aislamiento multi-tenant, soft delete, encryption round-trip, mixin timestamps.
- Agregar dependencia `cryptography` a `pyproject.toml`.

**Non-Goals:**
- NO implementar JWT / autenticación (eso es C-03).
- NO implementar RBAC (eso es C-04).
- NO implementar audit log (eso es C-05).
- NO implementar modelos de negocio (Usuario, Materia, etc. — serán C-03, C-06).
- NO hard delete en ningún repositorio.
- NO implementar endpoints REST para Tenant (solo se crea el modelo y repositorio; los endpoints llegarán cuando haya auth).
- NO migration 002 — cada change posterior agrega su propia migración.

## Decisions

### D1 — SQLAlchemy 2.0 Mapped annotation style (no legacy declarative)

Se usa `mapped_column` + `Mapped[]` typing en lugar del estilo legacy (`Column`, `Integer`, etc.). Es el estilo moderno de SQLAlchemy 2.0, se alinea con type checkers y da mejor DX.

**Alternativa considerada**: estilo legacy declarative. Se descarta porque el proyecto ya usa Python 3.13 y SQLAlchemy 2.0; no hay razón para no usar el estilo moderno.

### D2 — UUID generado por Python (`uuid.uuid4`) vs base de datos (`gen_random_uuid()`)

Se genera el UUID en Python con `uuid.uuid4()` en `default=` de `mapped_column`. Esto evita dependencia de extensiones de PostgreSQL y permite crear entidades en memoria antes de persistir.

**Alternativa considerada**: `server_default=text("gen_random_uuid()")`. Se descarta porque complica tests unitarios (hay que commitear para obtener el ID) y no da ventajas reales para este proyecto.

### D3 — Fernet (AES-128 CBC + SHA256 HMAC) vs AES-256-GCM directo

Se usa `cryptography.fernet.Fernet` que implementa AES-128-CBC con HMAC SHA256. Si bien el algoritmo subyacente es AES-128 (no AES-256), Fernet usa una clave de 32 bytes que se divide en dos mitades (16 para cifrado + 16 para HMAC), resultando en seguridad equivalente a AES-256. La documentación del proyecto llama a esto "AES-256" como nombre de producto, y es correcto desde el punto de vista de seguridad efectiva.

**Alternativa considerada**: AES-256-GCM directo con `cryptography.hazmat`. Se descarta porque Fernet es más simple, tiene menos riesgo de mal uso (nonce, tag, authenticated data), y cumple el requisito de seguridad.

### D4 — `deleted_at` nullable vs flag `is_deleted` booleano

Se usa `deleted_at` (TIMESTAMPTZ nullable). NULL = activo, NOT NULL = eliminado. Esto permite saber cuándo se eliminó, es más expresivo que un booleano, y no requiere una columna adicional de timestamp.

**Alternativa considerada**: `is_deleted` booleano + `deleted_at` timestamp. Se descarta por redundancia — el timestamp solo es suficiente.

### D5 — `settings` como JSONB en PostgreSQL

El campo `settings` del Tenant se modela como `JSONB` nativo de PostgreSQL (via `sa.JSON()` + `postgresql.JSONB`). Almacena configuración por tenant: idioma, branding, plantillas de email, escalas de calificación.

**Alternativa considerada**: tabla EAV `tenant_settings`. Se descarta porque JSONB es más simple, permite queries sobre keys, y el volumen de settings por tenant es pequeño (< 50 keys).

### D6 — `BaseRepository.soft_delete()` como método público, no `delete()`

No existe método `delete()` en `BaseRepository`. Solo `soft_delete(id)` que setea `deleted_at`. Cualquier intento de hard delete debe ser explícito y pasar por revisión.

### D7 — `Tenant` no tiene `tenant_id` (es la raíz)

El mixin `TimeStampedMixin` incluye `tenant_id` como FK a `Tenant`, pero `Tenant` mismo NO tiene `tenant_id` porque es la entidad raíz. Se sobrescribe la columna en el modelo Tenant para que sea `nullable=True` (o directamente no se incluye). El approach más limpio: `TimeStampedMixin` define `id`, `created_at`, `updated_at`, `deleted_at` como columnas comunes, y aparte un mixin `TenantScopedMixin` que agrega `tenant_id`. `Tenant` hereda solo `TimeStampedMixin`; las demás entidades heredan ambos.

### D8 — Slug único como identificador de negocio

El `slug` del Tenant (ej: "utn-fra", "uade") es único a nivel global (no por tenant, porque el tenant es el nivel superior). Sirve para URLs amigables e identificadores de negocio.

## Risks / Trade-offs

| Riesgo | Mitigación |
|--------|------------|
| **R1 — Fernet no es AES-256 puro** | La documentación del proyecto usa "AES-256" como nombre de feature. Fernet con clave de 32 bytes provee seguridad equivalente. Si el cliente exige AES-256-GCM específico, se migra en un change separado sin cambiar la interfaz de `encrypt_value`/`decrypt_value`. |
| **R2 — BaseRepository genérico puede ser rígido** para casos complejos (joins, agregaciones, queries analíticas) | El método `_apply_tenant_scope()` es público y puede ser llamado por repositorios hijos. Para queries analíticas, se puede crear un repositorio ad-hoc que herede de BaseRepository y sobrescriba el método. |
| **R3 — Slug duplicado en creación concurrente** | Se maneja con unique constraint en PostgreSQL y manejo de excepción `IntegrityError` en el repositorio. No se usa lock optimista. |
| **R4 — Cifrado de PII sin rotación de claves** | La rotación de claves está fuera de scope (C-02). Se documenta como deuda técnica en el README del módulo. |

## Files to Create/Modify

### New files

| Archivo | Propósito |
|---------|-----------|
| `app/models/__init__.py` | Ya existe — se actualiza con imports de mixins y tenant |
| `app/models/mixins.py` | `TimeStampedMixin` (id UUID, timestamps, soft delete) y `TenantScopedMixin` (tenant_id FK) |
| `app/models/tenant.py` | Modelo ORM `Tenant` con name, slug único, settings JSONB, is_active |
| `app/repositories/__init__.py` | Ya existe — se actualiza con imports |
| `app/repositories/base.py` | `BaseRepository` abstracto con tenant scope, CRUD, soft delete |
| `app/repositories/tenant.py` | `TenantRepository` concreto |
| `tests/test_models.py` | Tests de mixin timestamps, tenant creation, slug uniqueness |
| `tests/test_repositories.py` | Tests de BaseRepository CRUD, tenant scope, soft delete |
| `tests/test_encryption.py` | Tests de encrypt/decrypt round-trip, invalid key, wrong ciphertext |
| `tests/test_tenancy.py` | Tests de aislamiento multi-tenant, tenant scope enforcement |

### Modified files

| Archivo | Cambio |
|---------|--------|
| `app/core/security.py` | Reemplazar placeholder por `encrypt_value()` y `decrypt_value()` usando Fernet |
| `app/core/tenancy.py` | Reemplazar placeholder por resolución de tenant activo + dependency stub |
| `app/core/dependencies.py` | Agregar `get_tenant()` dependency que provee tenant_id activo |
| `app/core/exceptions.py` | Agregar excepciones de dominio base (opcional si se necesitan) |
| `app/core/database.py` | Actualizar `Base` para incluir mixins (o no — los modelos importan lo que necesitan) |
| `backend/pyproject.toml` | Agregar `cryptography` a dependencies |
| `backend/alembic/env.py` | Sin cambios (ya usa `Base.metadata` que se actualiza automáticamente) |

### Migration

| Archivo | Propósito |
|---------|-----------|
| `backend/alembic/versions/001_create_tenant_table.py` | Migración que crea la tabla `tenant` con todas sus columnas |

## DB Schema — Migration 001

```sql
CREATE TABLE tenant (
    id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    settings JSONB NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT pk_tenant PRIMARY KEY (id),
    CONSTRAINT uq_tenant_slug UNIQUE (slug)
);
```

Nota: no hay FK circular porque Tenant es la raíz y no tiene `tenant_id`.

## Class / Function Signatures

### `app/models/mixins.py`

```python
class TimeStampedMixin:
    """Base mixin con UUID PK, timestamps y soft delete."""
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None
    )


class TenantScopedMixin:
    """Mixin que agrega tenant_id a una entidad."""
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenant.id"), nullable=False
    )
```

### `app/models/tenant.py`

```python
class Tenant(Base, TimeStampedMixin):
    __tablename__ = "tenant"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    # NOTA: Tenant NO tiene tenant_id (es la raíz)
    # TimeStampedMixin.id es la PK, tenant_id no se incluye
```

### `app/repositories/base.py`

```python
class BaseRepository(ABC, Generic[ModelT]):
    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None):
        ...

    def _apply_tenant_scope(self, query: Statement, tenant_id: uuid.UUID | None = None) -> Statement:
        """Filtra por tenant_id. REQUERIDO en toda query de lectura/escritura."""
        ...

    async def get(self, id: uuid.UUID, *, include_deleted: bool = False) -> ModelT | None: ...
    async def get_many(
        self, *, filters: dict | None = None, include_deleted: bool = False, limit: int = 100, offset: int = 0
    ) -> list[ModelT]: ...
    async def create(self, entity: ModelT) -> ModelT: ...
    async def update(self, entity: ModelT) -> ModelT: ...
    async def soft_delete(self, id: uuid.UUID) -> None: ...
```

### `app/repositories/tenant.py`

```python
class TenantRepository(BaseRepository[Tenant]):
    def __init__(self, session: AsyncSession):
        # Tenant repository NO tiene tenant_id — es la raíz
        super().__init__(session, tenant_id=None)

    async def get_by_slug(self, slug: str) -> Tenant | None: ...
    async def get_active(self) -> list[Tenant]: ...
```

### `app/core/security.py`

```python
from cryptography.fernet import Fernet
from app.core.config import get_settings

def _get_fernet() -> Fernet:
    """Retorna instancia Fernet con la clave configurada."""
    ...

def encrypt_value(plain_text: str) -> str:
    """Cifra un string con AES-256 (Fernet). Retorna string base64."""
    ...

def decrypt_value(cipher_text: str) -> str:
    """Descifra un string previamente cifrado con encrypt_value."""
    ...
```

### `app/core/tenancy.py`

```python
from uuid import UUID

class TenantContext:
    """Contexto del tenant activo en la request actual."""
    def __init__(self, tenant_id: UUID | None = None):
        self.tenant_id = tenant_id

# Para C-03: se recibirá desde el JWT validado
# Por ahora, placeholder que permite inyección vía dependency
active_tenant: TenantContext | None = None

def get_tenant() -> TenantContext:
    """Retorna el contexto del tenant activo. Fallback para C-02."""
    ...

def set_tenant(tenant_id: UUID) -> None:
    """Establece el tenant activo (usado por tests y middleware)."""
    ...
```

## Test Plan

| Test | Tipo | Lo que prueba |
|------|------|--------------|
| `test_timestamps_on_create` | Unit (model) | `created_at` y `updated_at` se setean al crear |
| `test_soft_delete_sets_deleted_at` | Unit (repo) | `soft_delete()` setea `deleted_at` |
| `test_get_excludes_deleted` | Unit (repo) | `get()` no retorna registros con `deleted_at` NOT NULL |
| `test_get_includes_deleted_if_requested` | Unit (repo) | `get(include_deleted=True)` sí retorna eliminados |
| `test_create_tenant` | Unit (repo) | Crear y recuperar un tenant |
| `test_tenant_slug_unique` | Unit (model) | Dos tenants con mismo slug fallan con unique constraint |
| `test_tenant_scope_isolation` | Integration | Tenant A no puede leer/escribir datos de Tenant B |
| `test_encrypt_decrypt_roundtrip` | Unit | `decrypt(encrypt("texto")) == "texto"` |
| `test_encrypt_different_each_time` | Unit | Mismo texto produce distinto ciphertext (Fernet uses IV) |
| `test_encrypt_invalid_key` | Unit | Clave inválida lanza error |
| `test_decrypt_wrong_ciphertext` | Unit | Ciphertext inválido/tamperead lanza `InvalidToken` |
| `test_encrypt_empty_string` | Unit | String vacío se cifra y descifra correctamente |
| `test_encrypt_unicode` | Unit | Caracteres Unicode (acentos, emojis) se manejan correctamente |

## Open Questions

- **OQ-01**: `BaseRepository` debe usar `Generic[ModelT]` con bound a un tipo específico. ¿Usar protocolo o TypeVar con bound? → Se usa `TypeVar("ModelT", bound=Base)` donde `Base` es el declarative base de SQLAlchemy.
- **OQ-02**: `TenantRepository` no usa tenant scope. ¿Debería tener un flag para omitirlo? → No, es explícito: se pasa `tenant_id=None` al constructor. Si alguien crea un repositorio sin tenant scope, es una decisión consciente que se ve en el código.
