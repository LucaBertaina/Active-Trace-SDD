"""Tests for the Tareas (internal tasks) module — C-16.

Covers: enums, schemas, ORM models, repository, service, and API endpoints.
Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = [pytest.mark.requires_db]


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _crear_tenant(session: AsyncSession, slug: str = "test-tarea") -> "Tenant":
    """Create a test tenant."""
    from app.models.tenant import Tenant
    from app.repositories.tenant import TenantRepository

    tenant_repo = TenantRepository(session)
    tenant = Tenant(name="Test Tenant", slug=slug)
    await tenant_repo.create(tenant)
    return tenant


async def _crear_usuario(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    **kwargs: str,
) -> "User":
    """Create a minimal User record in the DB for FK integrity."""
    from app.models.user import User

    user = User(
        tenant_id=tenant_id,
        email=kwargs.get("email", f"user_{uuid.uuid4().hex[:8]}@test.com"),
        email_hash=kwargs.get("email_hash", uuid.uuid4().hex),
        password_hash="hash",
        nombre=kwargs.get("nombre", "Test"),
        apellidos=kwargs.get("apellidos", "User"),
    )
    session.add(user)
    await session.flush()
    return user


async def _crear_materia(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    **kwargs: str,
) -> "Materia":
    """Create a minimal Materia record in the DB for FK integrity."""
    from app.models.materia import Materia

    materia = Materia(
        tenant_id=tenant_id,
        codigo=kwargs.get("codigo", f"MAT_{uuid.uuid4().hex[:6]}"),
        nombre=kwargs.get("nombre", "Materia de prueba"),
    )
    session.add(materia)
    await session.flush()
    return materia


# ══════════════════════════════════════════════════════════════════════════════
# 9.1 — Enum tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoTareaEnum:
    """Suite: EstadoTarea enum values and string representations."""

    def test_enum_values(self):
        """GIVEN EstadoTarea enum
        WHEN values are accessed
        THEN they SHALL match expected strings."""
        from app.models.enums import EstadoTarea

        assert EstadoTarea.PENDIENTE.value == "Pendiente"
        assert EstadoTarea.EN_PROGRESO.value == "En progreso"
        assert EstadoTarea.RESUELTA.value == "Resuelta"
        assert EstadoTarea.CANCELADA.value == "Cancelada"

    def test_enum_is_str_enum(self):
        """GIVEN EstadoTarea
        WHEN checking inheritance
        THEN it SHALL inherit from str and enum.Enum."""
        from app.models.enums import EstadoTarea

        assert issubclass(EstadoTarea, str)
        assert issubclass(EstadoTarea, enum.Enum)

    def test_enum_members_count(self):
        """GIVEN EstadoTarea
        WHEN counting members
        THEN there SHALL be exactly 4."""
        from app.models.enums import EstadoTarea

        assert len(EstadoTarea) == 4


# ══════════════════════════════════════════════════════════════════════════════
# 9.2 — Schema validation tests
# ══════════════════════════════════════════════════════════════════════════════


class TestTareaSchemas:
    """Suite: Pydantic schema validation for tarea schemas."""

    def test_tarea_create_schema_valid(self):
        """GIVEN valid data for TareaCreateSchema
        WHEN the schema is instantiated
        THEN it SHALL be valid with expected defaults."""
        from app.schemas.tarea import TareaCreateSchema

        data = {
            "asignado_a": uuid.uuid4(),
            "descripcion": "Preparar informe mensual",
        }
        schema = TareaCreateSchema(**data)
        assert schema.asignado_a == data["asignado_a"]
        assert schema.descripcion == "Preparar informe mensual"
        assert schema.materia_id is None
        assert schema.contexto_id is None

    def test_tarea_create_schema_with_all_fields(self):
        """GIVEN valid data with all optional fields
        WHEN TareaCreateSchema is instantiated
        THEN it SHALL include all fields correctly."""
        from app.schemas.tarea import TareaCreateSchema

        materia_id = uuid.uuid4()
        asignado_a = uuid.uuid4()
        contexto_id = uuid.uuid4()
        data = {
            "materia_id": materia_id,
            "asignado_a": asignado_a,
            "descripcion": "Tarea con contexto",
            "contexto_id": contexto_id,
        }
        schema = TareaCreateSchema(**data)
        assert schema.materia_id == materia_id
        assert schema.contexto_id == contexto_id

    def test_tarea_create_schema_rejects_extra_fields(self):
        """GIVEN data with an undeclared field
        WHEN TareaCreateSchema is instantiated
        THEN a ValidationError SHALL be raised."""
        from pydantic import ValidationError
        from app.schemas.tarea import TareaCreateSchema

        data = {
            "asignado_a": uuid.uuid4(),
            "descripcion": "Test",
            "campo_extra": "no deberia estar",
        }
        with pytest.raises(ValidationError):
            TareaCreateSchema(**data)

    def test_tarea_update_schema_all_optional(self):
        """GIVEN an empty dict for TareaUpdateSchema
        WHEN the schema is instantiated
        THEN it SHALL be valid with all fields None."""
        from app.schemas.tarea import TareaUpdateSchema

        schema = TareaUpdateSchema()
        assert schema.asignado_a is None
        assert schema.estado is None

    def test_tarea_update_schema_extra_forbid(self):
        """GIVEN data with undeclared field
        WHEN TareaUpdateSchema is instantiated
        THEN ValidationError SHALL be raised."""
        from pydantic import ValidationError
        from app.schemas.tarea import TareaUpdateSchema

        with pytest.raises(ValidationError):
            TareaUpdateSchema(campo_extra="test")

    def test_tarea_update_schema_with_estado(self):
        """GIVEN valid estado for TareaUpdateSchema
        WHEN instantiated
        THEN the estado SHALL be set."""
        from app.schemas.tarea import TareaUpdateSchema
        from app.models.enums import EstadoTarea

        schema = TareaUpdateSchema(estado="En progreso")
        assert schema.estado == EstadoTarea.EN_PROGRESO

    def test_tarea_update_schema_with_asignado_a(self):
        """GIVEN valid asignado_a for TareaUpdateSchema
        WHEN instantiated
        THEN the field SHALL be set."""
        from app.schemas.tarea import TareaUpdateSchema

        uid = uuid.uuid4()
        schema = TareaUpdateSchema(asignado_a=uid)
        assert schema.asignado_a == uid

    def test_tarea_response_schema_from_attributes(self):
        """GIVEN TareaResponseSchema
        WHEN created with from_attributes
        THEN it SHALL accept all fields."""
        from app.schemas.tarea import TareaResponseSchema

        uid = uuid.uuid4()
        schema = TareaResponseSchema(
            id=uid,
            tenant_id=uuid.uuid4(),
            asignado_a=uuid.uuid4(),
            asignado_por=uuid.uuid4(),
            estado="Pendiente",
            descripcion="Test tarea",
        )
        assert schema.id == uid
        assert schema.estado.value == "Pendiente"

    def test_comentario_create_schema_valid(self):
        """GIVEN valid ComentarioCreateSchema
        WHEN instantiated
        THEN it SHALL have the texto field."""
        from app.schemas.tarea import ComentarioCreateSchema

        schema = ComentarioCreateSchema(texto="Un comentario")
        assert schema.texto == "Un comentario"

    def test_comentario_create_schema_rejects_empty(self):
        """GIVEN empty texto for ComentarioCreateSchema
        WHEN instantiated
        THEN ValidationError SHALL be raised."""
        from pydantic import ValidationError
        from app.schemas.tarea import ComentarioCreateSchema

        with pytest.raises(ValidationError):
            ComentarioCreateSchema(texto="")

    def test_comentario_tarea_schema_valid(self):
        """GIVEN ComentarioTareaSchema
        WHEN instantiated
        THEN all fields SHALL be set."""
        from app.schemas.tarea import ComentarioTareaSchema

        uid = uuid.uuid4()
        tarea_id = uuid.uuid4()
        schema = ComentarioTareaSchema(
            id=uid,
            tarea_id=tarea_id,
            autor_id=uuid.uuid4(),
            texto="Un comentario",
        )
        assert schema.id == uid
        assert schema.tarea_id == tarea_id
        assert schema.texto == "Un comentario"

    def test_tarea_list_schema_valid(self):
        """GIVEN TareaListSchema
        WHEN instantiated
        THEN it SHALL have summary fields."""
        from app.schemas.tarea import TareaListSchema

        schema = TareaListSchema(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            asignado_a=uuid.uuid4(),
            asignado_por=uuid.uuid4(),
            estado="Pendiente",
            descripcion="Resumen de tarea",
        )
        assert schema.descripcion == "Resumen de tarea"
        assert schema.estado.value == "Pendiente"
        assert schema.tenant_id is not None

    def test_tarea_detalle_schema_includes_comentarios(self):
        """GIVEN TareaDetalleSchema
        WHEN instantiated with comentarios
        THEN the comentarios list SHALL be present."""
        from app.schemas.tarea import ComentarioTareaSchema, TareaDetalleSchema

        comentario = ComentarioTareaSchema(
            id=uuid.uuid4(),
            tarea_id=uuid.uuid4(),
            autor_id=uuid.uuid4(),
            texto="Un comentario",
        )
        schema = TareaDetalleSchema(
            id=uuid.uuid4(),
            tenant_id=uuid.uuid4(),
            asignado_a=uuid.uuid4(),
            asignado_por=uuid.uuid4(),
            estado="Pendiente",
            descripcion="Tarea con comentarios",
            comentarios=[comentario],
        )
        assert len(schema.comentarios) == 1
        assert schema.comentarios[0].texto == "Un comentario"


# ══════════════════════════════════════════════════════════════════════════════
# Repository Tests
# ══════════════════════════════════════════════════════════════════════════════


@pytest_asyncio.fixture
async def tarea_repo_fixture(test_session: AsyncSession):
    """Create a test tenant + users and return (TareaRepository, tenant_id, usuario_asignado, usuario_asignador)."""
    from app.repositories.tarea_repository import TareaRepository

    tenant = await _crear_tenant(test_session, "repo-tarea")
    usuario_asignado = await _crear_usuario(test_session, tenant.id, email="repo_asignado@test.com")
    usuario_asignador = await _crear_usuario(test_session, tenant.id, email="repo_asignador@test.com")

    repo = TareaRepository(test_session, tenant_id=tenant.id)
    return repo, tenant.id, usuario_asignado, usuario_asignador


@pytest_asyncio.fixture
async def tarea_repo_with_tareas(tarea_repo_fixture, test_session: AsyncSession):
    """Create test tareas and return repo + tenant + users + list of tareas."""
    from app.models.tarea import Tarea
    from app.models.enums import EstadoTarea

    repo, tenant_id, usuario_asignado, usuario_asignador = tarea_repo_fixture

    tarea1 = Tarea(
        tenant_id=tenant_id,
        asignado_a=usuario_asignado.id,
        asignado_por=usuario_asignador.id,
        estado=EstadoTarea.PENDIENTE,
        descripcion="Primera tarea de prueba",
    )
    tarea2 = Tarea(
        tenant_id=tenant_id,
        asignado_a=usuario_asignado.id,
        asignado_por=usuario_asignador.id,
        estado=EstadoTarea.EN_PROGRESO,
        descripcion="Segunda tarea en progreso",
    )
    await repo.create(tarea1)
    await repo.create(tarea2)

    return repo, tenant_id, usuario_asignado, usuario_asignador, [tarea1, tarea2]


class TestTareaRepository:
    """Suite: TareaRepository CRUD and filtering."""

    async def test_create_and_get(self, test_session: AsyncSession, tarea_repo_fixture):
        """GIVEN a TareaRepository
        WHEN a tarea is created and retrieved
        THEN the record SHALL match."""
        from app.models.tarea import Tarea
        from app.models.enums import EstadoTarea

        repo, tenant_id, usuario_asignado, usuario_asignador = tarea_repo_fixture
        tarea = Tarea(
            tenant_id=tenant_id,
            asignado_a=usuario_asignado.id,
            asignado_por=usuario_asignador.id,
            estado=EstadoTarea.PENDIENTE,
            descripcion="Test CRUD",
        )
        created = await repo.create(tarea)
        retrieved = await repo.get(created.id)
        assert retrieved is not None
        assert retrieved.descripcion == "Test CRUD"
        assert retrieved.estado == EstadoTarea.PENDIENTE

    async def test_soft_delete(self, test_session: AsyncSession, tarea_repo_fixture):
        """GIVEN a tarea
        WHEN soft-deleted
        THEN deleted_at SHALL be set."""
        from app.models.tarea import Tarea
        from app.models.enums import EstadoTarea

        repo, tenant_id, usuario_asignado, usuario_asignador = tarea_repo_fixture
        tarea = Tarea(
            tenant_id=tenant_id,
            asignado_a=usuario_asignado.id,
            asignado_por=usuario_asignador.id,
            estado=EstadoTarea.PENDIENTE,
            descripcion="To delete",
        )
        created = await repo.create(tarea)
        await repo.soft_delete(created.id)
        deleted = await repo.get(created.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None
        # Normal get should return None
        normal = await repo.get(created.id)
        assert normal is None

    async def test_listar_sin_filtros(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN two tareas exist
        WHEN listar() is called without filters
        THEN both tareas SHALL be returned."""
        repo, _, _, _, _ = tarea_repo_with_tareas
        results = await repo.listar()
        assert len(results) == 2

    async def test_listar_filtro_por_estado(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN tareas with different estados
        WHEN listar(estado=PENDIENTE) is called
        THEN only Pendiente tareas SHALL be returned."""
        from app.models.enums import EstadoTarea

        repo, _, _, _, _ = tarea_repo_with_tareas
        results = await repo.listar(estado=EstadoTarea.PENDIENTE)
        assert len(results) == 1
        assert results[0].estado == EstadoTarea.PENDIENTE

    async def test_listar_filtro_por_asignado_a(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN tareas assigned to a user
        WHEN listar(asignado_a=<user_id>) is called
        THEN only matching tareas SHALL be returned."""
        repo, _, usuario_asignado, _, _ = tarea_repo_with_tareas
        results = await repo.listar(asignado_a=usuario_asignado.id)
        assert len(results) == 2

    async def test_listar_filtro_por_q(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN tareas with descripcion containing 'primera'
        WHEN listar(q='primera') is called
        THEN only the matching tarea SHALL be returned."""
        repo, _, _, _, _ = tarea_repo_with_tareas
        results = await repo.listar(q="primera")
        assert len(results) == 1
        assert "primera" in results[0].descripcion.lower()

    async def test_listar_filtro_por_q_no_match(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN no tarea matches the search
        WHEN listar(q='noexiste') is called
        THEN an empty list SHALL be returned."""
        repo, _, _, _, _ = tarea_repo_with_tareas
        results = await repo.listar(q="noexiste")
        assert len(results) == 0

    async def test_listar_filtros_combinados(self, test_session: AsyncSession, tarea_repo_fixture):
        """GIVEN tareas with various attributes
        WHEN multiple filters are applied
        THEN only matching tareas SHALL be returned."""
        from app.models.tarea import Tarea
        from app.models.enums import EstadoTarea

        repo, tenant_id, usuario_asignado, usuario_asignador = tarea_repo_fixture

        # Create a materia for testing
        materia = await _crear_materia(test_session, tenant_id)

        tarea = Tarea(
            tenant_id=tenant_id,
            asignado_a=usuario_asignado.id,
            asignado_por=usuario_asignador.id,
            estado=EstadoTarea.PENDIENTE,
            descripcion="Tarea con materia",
            materia_id=materia.id,
        )
        await repo.create(tarea)

        # Filter by both estado and materia_id
        results = await repo.listar(estado=EstadoTarea.PENDIENTE, materia_id=materia.id)
        assert len(results) == 1
        assert results[0].materia_id == materia.id


class TestComentarioTareaRepository:
    """Suite: ComentarioTareaRepository operations."""

    async def test_create_and_list(self, test_session: AsyncSession, tarea_repo_with_tareas):
        """GIVEN a tarea with comments
        WHEN creating and listing
        THEN the comments SHALL be retrievable."""
        from app.repositories.tarea_repository import ComentarioTareaRepository
        from app.models.tarea import ComentarioTarea

        repo, tenant_id, usuario_asignado, _, tareas = tarea_repo_with_tareas
        tarea = tareas[0]
        comentario_repo = ComentarioTareaRepository(test_session, tenant_id=tenant_id)

        comentario = ComentarioTarea(
            tenant_id=tenant_id,
            tarea_id=tarea.id,
            autor_id=usuario_asignado.id,
            texto="Un comentario de prueba",
        )
        created = await comentario_repo.create(comentario)
        assert created.id is not None
        assert created.texto == "Un comentario de prueba"

        results = await comentario_repo.listar_por_tarea(tarea.id)
        assert len(results) == 1
        assert results[0].texto == "Un comentario de prueba"

    async def test_listar_por_tarea_chronological_order(
        self, test_session: AsyncSession, tarea_repo_with_tareas,
    ):
        """GIVEN multiple comments on a tarea
        WHEN listar_por_tarea is called
        THEN comments SHALL be ordered by created_at ASC."""
        import asyncio
        from app.repositories.tarea_repository import ComentarioTareaRepository
        from app.models.tarea import ComentarioTarea
        from datetime import datetime, timezone

        repo, tenant_id, usuario_asignado, _, tareas = tarea_repo_with_tareas
        tarea = tareas[0]
        comentario_repo = ComentarioTareaRepository(test_session, tenant_id=tenant_id)

        c1 = ComentarioTarea(
            tenant_id=tenant_id, tarea_id=tarea.id, autor_id=usuario_asignado.id,
            texto="Primero",
        )
        await comentario_repo.create(c1)
        await asyncio.sleep(0.01)
        c2 = ComentarioTarea(
            tenant_id=tenant_id, tarea_id=tarea.id, autor_id=usuario_asignado.id,
            texto="Segundo",
        )
        await comentario_repo.create(c2)

        results = await comentario_repo.listar_por_tarea(tarea.id)
        assert len(results) == 2
        assert results[0].texto == "Primero"
        assert results[1].texto == "Segundo"


# ══════════════════════════════════════════════════════════════════════════════
# Service Tests
# ══════════════════════════════════════════════════════════════════════════════


@pytest_asyncio.fixture
async def tarea_service_fixture(test_session: AsyncSession):
    """Create a test tenant and return (TareaService, tenant_id, usuario_id, usuario_asignado_id)."""
    from app.services.tarea_service import TareaService

    tenant = await _crear_tenant(test_session, "svc-tarea")
    usuario = await _crear_usuario(test_session, tenant.id, email="svc_actual@test.com")
    usuario_asignado = await _crear_usuario(test_session, tenant.id, email="svc_asignado@test.com")

    service = TareaService(
        db=test_session,
        tenant_id=tenant.id,
        usuario_actual=usuario.id,
    )
    return service, tenant.id, usuario.id, usuario_asignado.id


class TestTareaServiceCrear:
    """Suite: TareaService.crear()."""

    async def test_crear_success(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN valid TareaCreateSchema
        WHEN crear is called
        THEN a Tarea SHALL be created with asignado_por set to current user."""
        from app.schemas.tarea import TareaCreateSchema

        service, _, usuario_id, usuario_asignado_id = tarea_service_fixture
        schema = TareaCreateSchema(
            asignado_a=usuario_asignado_id,
            descripcion="Tarea de prueba",
        )
        tarea = await service.crear(schema)
        assert tarea.id is not None
        assert tarea.descripcion == "Tarea de prueba"
        assert tarea.asignado_por == usuario_id
        assert tarea.asignado_a == usuario_asignado_id
        assert tarea.estado.value == "Pendiente"

    async def test_crear_with_materia(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a TareaCreateSchema with materia_id
        WHEN crear is called
        THEN the tarea SHALL reference the materia."""
        from app.schemas.tarea import TareaCreateSchema

        service, tenant_id, _, usuario_asignado_id = tarea_service_fixture
        materia = await _crear_materia(test_session, tenant_id)
        schema = TareaCreateSchema(
            asignado_a=usuario_asignado_id,
            descripcion="Tarea con materia",
            materia_id=materia.id,
        )
        tarea = await service.crear(schema)
        assert tarea.materia_id == materia.id


class TestTareaServiceActualizar:
    """Suite: TareaService.actualizar()."""

    async def test_update_estado_valido(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a tarea in Pendiente
        WHEN actualizar with estado=En progreso
        THEN the state SHALL update."""
        from app.schemas.tarea import TareaCreateSchema, TareaUpdateSchema
        from app.models.enums import EstadoTarea

        service, _, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Cambiar estado",
        ))
        update = TareaUpdateSchema(estado="En progreso")
        updated = await service.actualizar(created.id, update)
        assert updated is not None
        assert updated.estado == EstadoTarea.EN_PROGRESO

    async def test_update_estado_invalido_raises(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a tarea in Pendiente
        WHEN actualizar with estado=Resuelta (invalid transition)
        THEN ValueError SHALL be raised."""
        from app.schemas.tarea import TareaCreateSchema, TareaUpdateSchema

        service, _, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Transicion invalida",
        ))
        update = TareaUpdateSchema(estado="Resuelta")
        with pytest.raises(ValueError, match="Transición inválida"):
            await service.actualizar(created.id, update)

    async def test_delegar_tarea(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a tarea with asignado_a
        WHEN actualizar with a new asignado_a
        THEN the tarea SHALL be reassigned."""
        from app.schemas.tarea import TareaCreateSchema, TareaUpdateSchema

        service, tenant_id, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Delegar tarea",
        ))
        nuevo_asignado = await _crear_usuario(test_session, tenant_id, email="nuevo_asignado@test.com")
        update = TareaUpdateSchema(asignado_a=nuevo_asignado.id)
        updated = await service.actualizar(created.id, update)
        assert updated is not None
        assert updated.asignado_a == nuevo_asignado.id

    async def test_update_nonexistent_returns_none(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a non-existent tarea_id
        WHEN actualizar is called
        THEN None SHALL be returned."""
        from app.schemas.tarea import TareaUpdateSchema

        service, _, _, _ = tarea_service_fixture
        update = TareaUpdateSchema(estado="En progreso")
        result = await service.actualizar(uuid.uuid4(), update)
        assert result is None

    async def test_update_estado_y_delegacion_simultaneos(
        self, test_session: AsyncSession, tarea_service_fixture,
    ):
        """GIVEN a tarea
        WHEN actualizar with estado AND asignado_a
        THEN both SHALL be updated."""
        from app.schemas.tarea import TareaCreateSchema, TareaUpdateSchema
        from app.models.enums import EstadoTarea

        service, tenant_id, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Dual update",
        ))
        nuevo_asignado = await _crear_usuario(test_session, tenant_id, email="dual_asignado@test.com")
        update = TareaUpdateSchema(estado="En progreso", asignado_a=nuevo_asignado.id)
        updated = await service.actualizar(created.id, update)
        assert updated is not None
        assert updated.estado == EstadoTarea.EN_PROGRESO
        assert updated.asignado_a == nuevo_asignado.id

    async def test_validar_transicion_pendiente_a_cancelada(self):
        """GIVEN Pendiente state
        WHEN validating transition to Cancelada
        THEN it SHALL be valid."""
        from app.services.tarea_service import TareaService
        from app.models.enums import EstadoTarea

        assert TareaService._validar_transicion(EstadoTarea.PENDIENTE, EstadoTarea.CANCELADA) is True

    async def test_validar_transicion_invalida(self):
        """GIVEN Pendiente state
        WHEN validating transition to Resuelta
        THEN it SHALL be invalid."""
        from app.services.tarea_service import TareaService
        from app.models.enums import EstadoTarea

        assert TareaService._validar_transicion(EstadoTarea.PENDIENTE, EstadoTarea.RESUELTA) is False

    async def test_validar_transicion_resuelta_a_pendiente(self):
        """GIVEN Resuelta state
        WHEN validating transition to Pendiente (reabrir)
        THEN it SHALL be valid."""
        from app.services.tarea_service import TareaService
        from app.models.enums import EstadoTarea

        assert TareaService._validar_transicion(EstadoTarea.RESUELTA, EstadoTarea.PENDIENTE) is True

    async def test_validar_transicion_cancelada_a_pendiente(self):
        """GIVEN Cancelada state
        WHEN validating transition to Pendiente (reactivar)
        THEN it SHALL be valid."""
        from app.services.tarea_service import TareaService
        from app.models.enums import EstadoTarea

        assert TareaService._validar_transicion(EstadoTarea.CANCELADA, EstadoTarea.PENDIENTE) is True


class TestTareaServiceEliminar:
    """Suite: TareaService.eliminar()."""

    async def test_eliminar_existing(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN an existing tarea
        WHEN eliminar is called
        THEN True SHALL be returned."""
        from app.schemas.tarea import TareaCreateSchema

        service, _, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Eliminar test",
        ))
        result = await service.eliminar(created.id)
        assert result is True

    async def test_eliminar_nonexistent_returns_false(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a non-existent tarea_id
        WHEN eliminar is called
        THEN False SHALL be returned."""
        service, _, _, _ = tarea_service_fixture
        result = await service.eliminar(uuid.uuid4())
        assert result is False


class TestTareaServiceObtener:
    """Suite: TareaService.obtener()."""

    async def test_obtener_existing(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN an existing tarea
        WHEN obtener is called
        THEN a dict with tarea data SHALL be returned."""
        from app.schemas.tarea import TareaCreateSchema

        service, _, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Obtener test",
        ))
        result = await service.obtener(created.id)
        assert result is not None
        assert result["id"] == created.id
        assert result["descripcion"] == "Obtener test"
        assert result["comentarios"] == []

    async def test_obtener_nonexistent_returns_none(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a non-existent tarea_id
        WHEN obtener is called
        THEN None SHALL be returned."""
        service, _, _, _ = tarea_service_fixture
        result = await service.obtener(uuid.uuid4())
        assert result is None


class TestTareaServiceComentario:
    """Suite: TareaService.agregar_comentario()."""

    async def test_agregar_comentario_success(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN an existing tarea
        WHEN agregar_comentario is called
        THEN a ComentarioTarea SHALL be created."""
        from app.schemas.tarea import TareaCreateSchema

        service, _, _, usuario_asignado_id = tarea_service_fixture
        created = await service.crear(TareaCreateSchema(
            asignado_a=usuario_asignado_id, descripcion="Comentar",
        ))
        comentario = await service.agregar_comentario(created.id, "Este es un comentario")
        assert comentario.id is not None
        assert comentario.texto == "Este es un comentario"
        assert comentario.tarea_id == created.id

    async def test_agregar_comentario_nonexistent_raises(self, test_session: AsyncSession, tarea_service_fixture):
        """GIVEN a non-existent tarea_id
        WHEN agregar_comentario is called
        THEN ValueError SHALL be raised."""
        service, _, _, _ = tarea_service_fixture
        with pytest.raises(ValueError, match="Tarea no encontrada"):
            await service.agregar_comentario(uuid.uuid4(), "Comentario")


# ══════════════════════════════════════════════════════════════════════════════
# Audit constants tests
# ══════════════════════════════════════════════════════════════════════════════


class TestTareaAuditConstants:
    """Suite: AUDIT_TAREA_* constants are importable and correct."""

    def test_audit_constants_importable(self):
        """GIVEN audit_service module
        WHEN importing AUDIT_TAREA_* constants
        THEN they SHALL have correct values."""
        from app.services.audit_service import (
            AUDIT_TAREA_ACTUALIZAR_ESTADO,
            AUDIT_TAREA_COMENTAR,
            AUDIT_TAREA_CREAR,
            AUDIT_TAREA_DELEGAR,
        )

        assert AUDIT_TAREA_CREAR == "TAREA_CREAR"
        assert AUDIT_TAREA_ACTUALIZAR_ESTADO == "TAREA_ACTUALIZAR_ESTADO"
        assert AUDIT_TAREA_COMENTAR == "TAREA_COMENTAR"
        assert AUDIT_TAREA_DELEGAR == "TAREA_DELEGAR"


# ══════════════════════════════════════════════════════════════════════════════
# 9.3 — ORM model tests
# ══════════════════════════════════════════════════════════════════════════════


class TestTareaModel:
    """Suite: Tarea ORM model create, soft-delete, FKs."""

    async def _setup(self, session: AsyncSession):
        """Create tenant + users for tarea model tests."""
        tenant = await _crear_tenant(session, "tarea-orm")
        usuario_asignado = await _crear_usuario(session, tenant.id, email="asignado@test.com")
        usuario_asignador = await _crear_usuario(session, tenant.id, email="asignador@test.com")
        return tenant, usuario_asignado, usuario_asignador

    async def _create_tarea(self, session: AsyncSession, **kwargs) -> "Tarea":
        from app.models.tarea import Tarea
        from app.models.enums import EstadoTarea

        tenant = await _crear_tenant(session, "tarea-orm-2")
        usuario_asignado = await _crear_usuario(session, tenant.id, email="asignado2@test.com")
        usuario_asignador = await _crear_usuario(session, tenant.id, email="asignador2@test.com")

        tarea = Tarea(
            tenant_id=tenant.id,
            asignado_a=usuario_asignado.id,
            asignado_por=usuario_asignador.id,
            estado=kwargs.get("estado", EstadoTarea.PENDIENTE),
            descripcion=kwargs.get("descripcion", "Tarea de prueba"),
            materia_id=kwargs.get("materia_id"),
            contexto_id=kwargs.get("contexto_id"),
        )
        session.add(tarea)
        await session.flush()
        await session.refresh(tarea)
        return tarea, tenant.id

    async def test_create_minimal(self, test_session: AsyncSession):
        """GIVEN a Tarea with required fields
        WHEN persisted to DB
        THEN it SHALL have UUID PK, timestamps, defaults."""
        tarea, _ = await self._create_tarea(test_session)
        assert tarea.id is not None
        assert isinstance(tarea.id, uuid.UUID)
        assert tarea.created_at is not None
        assert tarea.updated_at is not None
        assert tarea.deleted_at is None
        assert tarea.estado.value == "Pendiente"

    async def test_materia_id_nullable(self, test_session: AsyncSession):
        """GIVEN a Tarea without materia_id
        WHEN persisted
        THEN materia_id SHALL be None."""
        tarea, _ = await self._create_tarea(test_session, materia_id=None)
        assert tarea.materia_id is None

    async def test_contexto_id_nullable(self, test_session: AsyncSession):
        """GIVEN a Tarea without contexto_id
        WHEN persisted
        THEN contexto_id SHALL be None."""
        tarea, _ = await self._create_tarea(test_session, contexto_id=None)
        assert tarea.contexto_id is None

    async def test_soft_delete_sets_deleted_at(self, test_session: AsyncSession):
        """GIVEN a Tarea record
        WHEN soft-deleted
        THEN deleted_at SHALL be set."""
        from app.repositories.tarea_repository import TareaRepository

        tarea, tenant_id = await self._create_tarea(test_session)
        repo = TareaRepository(test_session, tenant_id=tenant_id)
        await repo.soft_delete(tarea.id)
        deleted = await repo.get(tarea.id, include_deleted=True)
        assert deleted is not None
        assert deleted.deleted_at is not None


class TestComentarioTareaModel:
    """Suite: ComentarioTarea ORM model."""

    async def test_create_comentario(self, test_session: AsyncSession):
        """GIVEN a ComentarioTarea
        WHEN persisted to DB
        THEN it SHALL have UUID PK and timestamps."""
        from app.models.tarea import ComentarioTarea, Tarea
        from app.models.enums import EstadoTarea

        tenant = await _crear_tenant(test_session, "comentario-orm")
        usuario = await _crear_usuario(test_session, tenant.id)
        usuario_asignador = await _crear_usuario(test_session, tenant.id, email="asignador3@test.com")

        tarea = Tarea(
            tenant_id=tenant.id,
            asignado_a=usuario.id,
            asignado_por=usuario_asignador.id,
            estado=EstadoTarea.PENDIENTE,
            descripcion="Tarea con comentario",
        )
        test_session.add(tarea)
        await test_session.flush()

        comentario = ComentarioTarea(
            tenant_id=tenant.id,
            tarea_id=tarea.id,
            autor_id=usuario.id,
            texto="Este es un comentario",
        )
        test_session.add(comentario)
        await test_session.flush()
        await test_session.refresh(comentario)

        assert comentario.id is not None
        assert isinstance(comentario.id, uuid.UUID)
        assert comentario.texto == "Este es un comentario"
        assert comentario.created_at is not None


# ══════════════════════════════════════════════════════════════════════════════
# 9.10 — API integration tests
# ══════════════════════════════════════════════════════════════════════════════


class TestTareaAPI:
    """Suite: Full API integration tests for /api/v1/tareas endpoints.

    Covers: CRUD, comment endpoints, permission enforcement (403/404/422),
    and scope filtering (propio vs global).
    """

    @pytest_asyncio.fixture
    async def tarea_api_client(self, test_session):
        """Create a FastAPI test client with ADMIN role + tareas:gestionar (global).

        Creates a real Tenant, Rol, Permiso, RolPermiso, and User in the DB,
        then overrides ``get_db`` and ``get_current_user`` so API calls use
        this authenticated context.
        """
        from app.core.dependencies import get_current_user, get_db
        from app.main import create_app
        from app.schemas.auth import CurrentUser

        app = create_app()

        # ── Tenant ──────────────────────────────────────────────────────
        from app.models.tenant import Tenant
        from app.repositories.tenant import TenantRepository

        tenant_repo = TenantRepository(test_session)
        tenant = Tenant(name="Tarea API Tenant", slug="tarea-api-tenant")
        await tenant_repo.create(tenant)

        # ── ADMIN role ──────────────────────────────────────────────────
        from app.models.rol import Rol

        admin_role = Rol(nombre="ADMIN", descripcion="Administrator role")
        test_session.add(admin_role)
        await test_session.flush()

        # ── tareas:gestionar permission ─────────────────────────────────
        from app.models.permiso import Permiso

        permiso = Permiso(
            codigo="tareas:gestionar",
            modulo="tareas",
            accion="gestionar",
            descripcion="Gestionar tareas internas",
        )
        test_session.add(permiso)
        await test_session.flush()

        # ── Grant global alcance to ADMIN ───────────────────────────────
        from app.models.rol_permiso import RolPermiso

        rp = RolPermiso(rol_id=admin_role.id, permiso_id=permiso.id, alcance="global")
        test_session.add(rp)
        await test_session.flush()

        # ── Real User in DB ─────────────────────────────────────────────
        from app.models.user import User

        usuario_db = User(
            tenant_id=tenant.id,
            email="admin_tarea@test.com",
            email_hash="admin_tarea_hash",
            password_hash="hash",
            nombre="Admin",
            apellidos="Tarea",
        )
        test_session.add(usuario_db)
        await test_session.flush()

        dummy_user = CurrentUser(
            id=usuario_db.id,
            tenant_id=tenant.id,
            roles=["ADMIN"],
            email="admin_tarea@test.com",
            nombre="Admin",
            apellidos="Tarea",
        )

        # ── Override DI ────────────────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return dummy_user

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            client._current_user_id = usuario_db.id
            yield client

    @pytest_asyncio.fixture
    async def tarea_scope_client(self, test_session):
        """Create a test client with COORDINADOR role (global alcance)
        and two DB users for scope filtering tests.

        Returns an ``AsyncClient`` with ``_user_ids = (user1_id, user2_id)``.
        """
        from app.core.dependencies import get_current_user, get_db
        from app.main import create_app
        from app.schemas.auth import CurrentUser

        app = create_app()

        # ── Tenant ──────────────────────────────────────────────────────
        from app.models.tenant import Tenant
        from app.repositories.tenant import TenantRepository

        tenant_repo = TenantRepository(test_session)
        tenant = Tenant(name="Scope Tenant", slug="scope-tenant")
        await tenant_repo.create(tenant)

        # ── COORDINADOR role ────────────────────────────────────────────
        from app.models.rol import Rol

        coord_role = Rol(nombre="COORDINADOR", descripcion="Coordinador role")
        test_session.add(coord_role)
        await test_session.flush()

        # ── tareas:gestionar permission ─────────────────────────────────
        from app.models.permiso import Permiso

        permiso = Permiso(
            codigo="tareas:gestionar",
            modulo="tareas",
            accion="gestionar",
            descripcion="Gestionar tareas internas",
        )
        test_session.add(permiso)
        await test_session.flush()

        # ── Grant global alcance to COORDINADOR ─────────────────────────
        from app.models.rol_permiso import RolPermiso

        rp = RolPermiso(rol_id=coord_role.id, permiso_id=permiso.id, alcance="global")
        test_session.add(rp)
        await test_session.flush()

        # ── Two real users in DB ────────────────────────────────────────
        from app.models.user import User

        user1 = User(
            tenant_id=tenant.id,
            email="scope_user1@test.com",
            email_hash="scope_user1_hash",
            password_hash="hash",
            nombre="Scope",
            apellidos="Uno",
        )
        user2 = User(
            tenant_id=tenant.id,
            email="scope_user2@test.com",
            email_hash="scope_user2_hash",
            password_hash="hash",
            nombre="Scope",
            apellidos="Dos",
        )
        test_session.add(user1)
        test_session.add(user2)
        await test_session.flush()

        dummy_user = CurrentUser(
            id=user1.id,
            tenant_id=tenant.id,
            roles=["COORDINADOR"],
            email="scope_user1@test.com",
            nombre="Scope",
            apellidos="Uno",
        )

        # ── Override DI ────────────────────────────────────────────────
        async def _override_get_db():
            yield test_session

        async def _override_get_current_user():
            return dummy_user

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = _override_get_current_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            client._user_ids = (user1.id, user2.id)
            client._current_user_id = user1.id
            yield client

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _create_tarea_via_api(self, client, asignado_a=None):
        """POST /api/v1/tareas with optional ``asignado_a`` (defaults to current user)."""
        if asignado_a is None:
            asignado_a = client._current_user_id
        payload = {
            "asignado_a": str(asignado_a),
            "descripcion": "Tarea de prueba API",
        }
        return await client.post("/api/v1/tareas", json=payload)

    # ──────────────────────────────────────────────────────────────────────────
    # CRUD Tests (tarea_api_client — user has tareas:gestionar)
    # ──────────────────────────────────────────────────────────────────────────

    async def test_list_tareas_returns_200(self, tarea_api_client):
        """GIVEN an authenticated user with tareas:gestionar
        WHEN GET /api/v1/tareas is called
        THEN status 200 and a JSON array SHALL be returned."""
        response = await tarea_api_client.get("/api/v1/tareas")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_create_tarea_returns_201(self, tarea_api_client):
        """GIVEN valid payload
        WHEN POST /api/v1/tareas is called
        THEN status 201 and tarea with id SHALL be returned."""
        payload = {
            "asignado_a": str(tarea_api_client._current_user_id),
            "descripcion": "Nueva tarea API",
        }
        response = await tarea_api_client.post("/api/v1/tareas", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["descripcion"] == "Nueva tarea API"
        assert data["estado"] == "Pendiente"

    async def test_get_tarea_returns_200(self, tarea_api_client):
        """GIVEN an existing tarea
        WHEN GET /api/v1/tareas/{id} is called
        THEN status 200 and tarea data SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        response = await tarea_api_client.get(f"/api/v1/tareas/{tarea_id}")
        assert response.status_code == 200
        assert response.json()["id"] == tarea_id

    async def test_get_tarea_returns_404(self, tarea_api_client):
        """GIVEN a non-existent UUID
        WHEN GET /api/v1/tareas/{id} is called
        THEN status 404 SHALL be returned."""
        response = await tarea_api_client.get(f"/api/v1/tareas/{uuid.uuid4()}")
        assert response.status_code == 404

    async def test_update_tarea_returns_200(self, tarea_api_client):
        """GIVEN an existing tarea in Pendiente
        WHEN PUT /api/v1/tareas/{id} with estado=En progreso (valid transition)
        THEN status 200 and updated tarea SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        update = {"estado": "En progreso"}
        response = await tarea_api_client.put(f"/api/v1/tareas/{tarea_id}", json=update)
        assert response.status_code == 200
        assert response.json()["estado"] == "En progreso"

    async def test_update_tarea_invalid_transition_returns_422(self, tarea_api_client):
        """GIVEN a tarea in Pendiente state
        WHEN PUT /api/v1/tareas/{id} with estado=Resuelta (invalid transition)
        THEN status 422 SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        update = {"estado": "Resuelta"}
        response = await tarea_api_client.put(f"/api/v1/tareas/{tarea_id}", json=update)
        assert response.status_code == 422

    async def test_update_tarea_returns_404(self, tarea_api_client):
        """GIVEN a non-existent tarea
        WHEN PUT /api/v1/tareas/{id} is called
        THEN status 404 SHALL be returned."""
        update = {"estado": "En progreso"}
        response = await tarea_api_client.put(f"/api/v1/tareas/{uuid.uuid4()}", json=update)
        assert response.status_code == 404

    async def test_delete_tarea_returns_204(self, tarea_api_client):
        """GIVEN an existing tarea
        WHEN DELETE /api/v1/tareas/{id} is called
        THEN status 204 SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        response = await tarea_api_client.delete(f"/api/v1/tareas/{tarea_id}")
        assert response.status_code == 204

    async def test_delete_tarea_returns_404(self, tarea_api_client):
        """GIVEN a non-existent tarea
        WHEN DELETE /api/v1/tareas/{id} is called
        THEN status 404 SHALL be returned."""
        response = await tarea_api_client.delete(f"/api/v1/tareas/{uuid.uuid4()}")
        assert response.status_code == 404

    # ──────────────────────────────────────────────────────────────────────────
    # Comment Tests (tarea_api_client)
    # ──────────────────────────────────────────────────────────────────────────

    async def test_add_comentario_returns_201(self, tarea_api_client):
        """GIVEN an existing tarea
        WHEN POST /api/v1/tareas/{id}/comentarios with valid texto
        THEN status 201 and comentario SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        payload = {"texto": "Un comentario de prueba"}
        response = await tarea_api_client.post(
            f"/api/v1/tareas/{tarea_id}/comentarios", json=payload,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["texto"] == "Un comentario de prueba"
        assert data["tarea_id"] == tarea_id

    async def test_add_comentario_to_nonexistent_tarea_returns_404(self, tarea_api_client):
        """GIVEN a non-existent tarea ID
        WHEN POST /api/v1/tareas/{id}/comentarios
        THEN status 404 SHALL be returned."""
        payload = {"texto": "Comentario a tarea inexistente"}
        response = await tarea_api_client.post(
            f"/api/v1/tareas/{uuid.uuid4()}/comentarios", json=payload,
        )
        assert response.status_code == 404

    async def test_list_comentarios_returns_200(self, tarea_api_client):
        """GIVEN a tarea with comments
        WHEN GET /api/v1/tareas/{id}/comentarios is called
        THEN status 200 and a JSON array SHALL be returned."""
        create_resp = await self._create_tarea_via_api(tarea_api_client)
        tarea_id = create_resp.json()["id"]

        # Add a comment first
        await tarea_api_client.post(
            f"/api/v1/tareas/{tarea_id}/comentarios",
            json={"texto": "Comentario para listar"},
        )

        response = await tarea_api_client.get(f"/api/v1/tareas/{tarea_id}/comentarios")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    # ──────────────────────────────────────────────────────────────────────────
    # Permission Enforcement Tests (async_client — no roles = 403)
    # ──────────────────────────────────────────────────────────────────────────

    async def test_create_tarea_without_permission_returns_403(self, async_client):
        """GIVEN a user without tareas:gestionar
        WHEN POST /api/v1/tareas is called
        THEN status 403 SHALL be returned."""
        payload = {
            "asignado_a": str(uuid.uuid4()),
            "descripcion": "Sin permiso",
        }
        response = await async_client.post("/api/v1/tareas", json=payload)
        assert response.status_code == 403

    async def test_update_tarea_without_permission_returns_403(self, async_client):
        """GIVEN a user without tareas:gestionar
        WHEN PUT /api/v1/tareas/{id} is called
        THEN status 403 SHALL be returned."""
        update = {"estado": "En progreso"}
        response = await async_client.put(f"/api/v1/tareas/{uuid.uuid4()}", json=update)
        assert response.status_code == 403

    async def test_delete_tarea_without_permission_returns_403(self, async_client):
        """GIVEN a user without tareas:gestionar
        WHEN DELETE /api/v1/tareas/{id} is called
        THEN status 403 SHALL be returned."""
        response = await async_client.delete(f"/api/v1/tareas/{uuid.uuid4()}")
        assert response.status_code == 403

    # ──────────────────────────────────────────────────────────────────────────
    # Scope Filtering Tests (tarea_scope_client — COORDINADOR, global alcance)
    # ──────────────────────────────────────────────────────────────────────────

    async def test_scope_global_returns_all_tareas(self, tarea_scope_client):
        """GIVEN a COORDINADOR user with global alcance
        AND tareas exist assigned to different users
        WHEN GET /api/v1/tareas?scope=global
        THEN all tareas in the tenant SHALL be returned."""
        user1_id, user2_id = tarea_scope_client._user_ids

        # Create one tarea per user
        resp1 = await self._create_tarea_via_api(tarea_scope_client, asignado_a=user1_id)
        assert resp1.status_code == 201
        resp2 = await self._create_tarea_via_api(tarea_scope_client, asignado_a=user2_id)
        assert resp2.status_code == 201

        # scope=global → no asignado_a filter → both tareas visible
        response = await tarea_scope_client.get("/api/v1/tareas?scope=global")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    async def test_scope_propio_returns_only_own_tareas(self, tarea_scope_client):
        """GIVEN a COORDINADOR user
        AND tareas exist assigned to different users
        WHEN GET /api/v1/tareas?scope=propio
        THEN only tareas where asignado_a=current_user SHALL be returned."""
        user1_id, user2_id = tarea_scope_client._user_ids

        # Create one tarea per user
        resp1 = await self._create_tarea_via_api(tarea_scope_client, asignado_a=user1_id)
        assert resp1.status_code == 201
        tarea1_id = resp1.json()["id"]
        resp2 = await self._create_tarea_via_api(tarea_scope_client, asignado_a=user2_id)
        assert resp2.status_code == 201

        # scope=propio → only tareas where asignado_a=user1
        response = await tarea_scope_client.get("/api/v1/tareas?scope=propio")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == tarea1_id
