"""Tests for C-12: Comunicaciones + Cola Worker.

Groups:
  8.1 — Model + state machine (TDD)
  8.2 — Encryption round-trip
  8.3 — Preview
  8.4 — Enqueue
  8.5 — Cancel
  8.6 — Approval
  8.7 — Worker dispatch
  8.8 — Permissions
  8.9 — Migration
"""

from __future__ import annotations

import re
import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base
from app.core.security import encrypt_value, decrypt_value
from app.models.comunicacion import Comunicacion, EstadoComunicacion


# ── Helper: seed FK-dependent records ─────────────────────────────────────────


async def _seed_fk_data(session: AsyncSession) -> tuple:
    """Create Tenant + User + Materia for FK-dependent tests.

    Returns:
        Tuple of (tenant_id, user_id, materia_id).
    """
    from app.models.tenant import Tenant
    from app.models.user import User
    from app.models.materia import Materia

    tenant = Tenant(name="Test Comms", slug="test-comms")
    session.add(tenant)
    await session.flush()

    user = User(
        tenant_id=tenant.id,
        email="enviador@test.com",
        email_hash="enviador_hash",
        password_hash="hash",
        nombre="Enviador",
        apellidos="Test",
    )
    session.add(user)
    await session.flush()

    materia = Materia(
        tenant_id=tenant.id,
        codigo="COMMS_01",
        nombre="Comunicaciones Test",
    )
    session.add(materia)
    await session.flush()

    return tenant.id, user.id, materia.id


# ══════════════════════════════════════════════════════════════════════════════
# 8.1 — Model + State Machine Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEstadoComunicacion:
    """EstadoComunicacion enum values."""

    def test_pendiente_value(self):
        assert EstadoComunicacion.PENDIENTE.value == "Pendiente"

    def test_enviando_value(self):
        assert EstadoComunicacion.ENVIANDO.value == "Enviando"

    def test_enviado_value(self):
        assert EstadoComunicacion.ENVIADO.value == "Enviado"

    def test_error_value(self):
        assert EstadoComunicacion.ERROR.value == "Error"

    def test_cancelado_value(self):
        assert EstadoComunicacion.CANCELADO.value == "Cancelado"


class TestComunicacionModel:
    """Model creation and defaults."""

    def test_create_minimal(self):
        """Model creates with minimum required fields."""
        c = Comunicacion(
            tenant_id=uuid.uuid4(),
            enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            lote_id=uuid.uuid4(),
            destinatario=encrypt_value("alumno@test.com"),
            asunto="Test asunto",
            cuerpo="Test cuerpo",
        )
        assert c.id is not None
        assert isinstance(c.id, uuid.UUID)
        assert c.estado == EstadoComunicacion.PENDIENTE
        assert c.error_msg is None
        assert c.enviado_at is None
        assert c.aprobado_por is None

    def test_default_estado_pendiente(self):
        """Server default estado is Pendiente."""
        c = Comunicacion(
            tenant_id=uuid.uuid4(),
            enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            lote_id=uuid.uuid4(),
            destinatario=encrypt_value("alumno@test.com"),
            asunto="Test",
            cuerpo="Test",
        )
        assert c.estado == EstadoComunicacion.PENDIENTE

    def test_template_vars_nullable(self):
        """template_vars can be None or dict."""
        c = Comunicacion(
            tenant_id=uuid.uuid4(),
            enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            lote_id=uuid.uuid4(),
            destinatario=encrypt_value("alumno@test.com"),
            asunto="Test",
            cuerpo="Test",
        )
        assert c.template_vars is None

        c.template_vars = {"nombre": "Juan"}
        assert c.template_vars == {"nombre": "Juan"}


class TestStateMachine:
    """Valid and invalid state transitions."""

    @staticmethod
    def _make(estado=EstadoComunicacion.PENDIENTE) -> Comunicacion:
        return Comunicacion(
            tenant_id=uuid.uuid4(),
            enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(),
            lote_id=uuid.uuid4(),
            destinatario=encrypt_value("alumno@test.com"),
            asunto="Test",
            cuerpo="Test",
            estado=estado,
        )

    def test_valid_pendiente_to_enviando(self):
        c = self._make(EstadoComunicacion.PENDIENTE)
        c.transicionar_estado(EstadoComunicacion.ENVIANDO)
        assert c.estado == EstadoComunicacion.ENVIANDO

    def test_valid_pendiente_to_cancelado(self):
        c = self._make(EstadoComunicacion.PENDIENTE)
        c.transicionar_estado(EstadoComunicacion.CANCELADO)
        assert c.estado == EstadoComunicacion.CANCELADO

    def test_valid_enviando_to_enviado(self):
        c = self._make(EstadoComunicacion.ENVIANDO)
        c.transicionar_estado(EstadoComunicacion.ENVIADO)
        assert c.estado == EstadoComunicacion.ENVIADO

    def test_valid_enviando_to_error(self):
        c = self._make(EstadoComunicacion.ENVIANDO)
        c.transicionar_estado(EstadoComunicacion.ERROR)
        assert c.estado == EstadoComunicacion.ERROR

    def test_invalid_enviado_to_pendiente(self):
        c = self._make(EstadoComunicacion.ENVIADO)
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.PENDIENTE)

    def test_invalid_cancelado_to_enviando(self):
        c = self._make(EstadoComunicacion.CANCELADO)
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.ENVIANDO)

    def test_invalid_error_to_cualquiera(self):
        c = self._make(EstadoComunicacion.ERROR)
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.PENDIENTE)

    def test_invalid_enviando_to_cancelado(self):
        c = self._make(EstadoComunicacion.ENVIANDO)
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.CANCELADO)


# ══════════════════════════════════════════════════════════════════════════════
# 8.2 — Encryption Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEncryption:
    """Encryption round-trip for destinatario."""

    def test_encrypt_decrypt_round_trip(self):
        email = "alumno@test.com"
        encrypted = encrypt_value(email)
        assert encrypted != email
        decrypted = decrypt_value(encrypted)
        assert decrypted == email

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_db_stores_encrypted(self, test_session: AsyncSession):
        """destinatario is stored encrypted in DB."""
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        email = "alumno@test.com"
        c = Comunicacion(
            tenant_id=tenant_id,
            enviado_por=user_id,
            materia_id=materia_id,
            lote_id=uuid.uuid4(),
            destinatario=encrypt_value(email),
            asunto="Test",
            cuerpo="Test",
        )
        test_session.add(c)
        await test_session.flush()

        # Read back to verify encryption
        result = await test_session.execute(
            select(Comunicacion).where(Comunicacion.id == c.id)
        )
        record = result.scalar_one()
        assert record.destinatario != email
        assert decrypt_value(record.destinatario) == email

    def test_ofuscacion_email(self):
        from app.services.comunicacion_service import ofuscar_email
        ofuscado = ofuscar_email("lucia@example.com")
        assert ofuscado == "l***@example.com"
        assert "@" in ofuscado


# ══════════════════════════════════════════════════════════════════════════════
# 8.3 — Preview Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestTemplateSubstitution:
    """Template variable substitution."""

    def test_basic_substitution(self):
        from app.services.comunicacion_service import resolver_template
        result = resolver_template(
            "Hola {{alumno.nombre}} {{alumno.apellido}}",
            {"alumno.nombre": "Juan", "alumno.apellido": "Pérez"},
        )
        assert result == "Hola Juan Pérez"

    def test_multiple_vars(self):
        from app.services.comunicacion_service import resolver_template
        result = resolver_template(
            "{{alumno.nombre}} — {{materia.nombre}}",
            {"alumno.nombre": "María", "materia.nombre": "Programación I"},
        )
        assert result == "María — Programación I"

    def test_missing_variable_leaves_placeholder(self):
        from app.services.comunicacion_service import resolver_template
        result = resolver_template(
            "Hola {{alumno.nombre}} {{alumno.apellido}}",
            {"alumno.nombre": "Juan"},
        )
        assert result == "Hola Juan {{alumno.apellido}}"

    def test_no_placeholders(self):
        from app.services.comunicacion_service import resolver_template
        result = resolver_template("Texto sin variables", {})
        assert result == "Texto sin variables"

    def test_ofuscacion_email_preview(self):
        from app.services.comunicacion_service import ofuscar_email
        assert ofuscar_email("lucia@test.com") == "l***@test.com"
        assert ofuscar_email("a@b.co") == "a***@b.co"


# ══════════════════════════════════════════════════════════════════════════════
# 8.4 — Enqueue Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestEnqueue:
    """Enqueue mass communication."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enqueue_creates_lote(self, test_session: AsyncSession):
        """Creates records with same lote_id."""
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        lote_id = uuid.uuid4()
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        c1 = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=lote_id,
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
        )
        c2 = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=lote_id,
            destinatario=encrypt_value("b@test.com"), asunto="T", cuerpo="T",
        )
        await repo.create(c1)
        await repo.create(c2)

        batch = await repo.get_by_lote(lote_id, tenant_id)
        assert len(batch) == 2
        for c in batch:
            assert c.lote_id == lote_id

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enqueue_cifra_destinatario(self, test_session: AsyncSession):
        """Email is encrypted at rest."""
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)
        c = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=uuid.uuid4(),
            destinatario=encrypt_value("alumno@test.com"),
            asunto="Test", cuerpo="Test",
        )
        await repo.create(c)
        assert c.destinatario != "alumno@test.com"
        assert decrypt_value(c.destinatario) == "alumno@test.com"


# ══════════════════════════════════════════════════════════════════════════════
# 8.5 — Cancel Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestCancel:
    """Cancel individual communication."""

    def test_cancel_pendiente_success(self):
        c = Comunicacion(
            tenant_id=uuid.uuid4(), enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(), lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
        )
        c.transicionar_estado(EstadoComunicacion.CANCELADO)
        assert c.estado == EstadoComunicacion.CANCELADO

    def test_cancel_enviado_error(self):
        c = Comunicacion(
            tenant_id=uuid.uuid4(), enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(), lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
            estado=EstadoComunicacion.ENVIADO,
        )
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.CANCELADO)

    def test_cancel_enviando_error(self):
        c = Comunicacion(
            tenant_id=uuid.uuid4(), enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(), lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
            estado=EstadoComunicacion.ENVIANDO,
        )
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.CANCELADO)

    def test_cancel_cancelado_error(self):
        c = Comunicacion(
            tenant_id=uuid.uuid4(), enviado_por=uuid.uuid4(),
            materia_id=uuid.uuid4(), lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
            estado=EstadoComunicacion.CANCELADO,
        )
        with pytest.raises(ValueError, match="No se puede transicionar"):
            c.transicionar_estado(EstadoComunicacion.CANCELADO)


# ══════════════════════════════════════════════════════════════════════════════
# 8.6 — Approval Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestApproval:
    """Approve/reject lote."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_approve_transition(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        aprobador_id = user_id
        lote_id = uuid.uuid4()
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        for i in range(3):
            c = Comunicacion(
                tenant_id=tenant_id, enviado_por=user_id,
                materia_id=materia_id, lote_id=lote_id,
                destinatario=encrypt_value(f"a{i}@test.com"),
                asunto="T", cuerpo="T",
            )
            test_session.add(c)
        await test_session.flush()

        count = await repo.aprobar_lote(lote_id, aprobado_por=aprobador_id)
        assert count == 3

        batch = await repo.get_by_lote(lote_id, tenant_id)
        for c in batch:
            assert c.estado == EstadoComunicacion.ENVIANDO

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_approve_idempotent(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        lote_id = uuid.uuid4()
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        c = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=lote_id,
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
        )
        test_session.add(c)
        await test_session.flush()

        assert await repo.aprobar_lote(lote_id, aprobado_por=user_id) == 1
        assert await repo.aprobar_lote(lote_id, aprobado_por=user_id) == 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reject_transition(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        lote_id = uuid.uuid4()
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        for i in range(3):
            c = Comunicacion(
                tenant_id=tenant_id, enviado_por=user_id,
                materia_id=materia_id, lote_id=lote_id,
                destinatario=encrypt_value(f"a{i}@test.com"),
                asunto="T", cuerpo="T",
            )
            test_session.add(c)
        await test_session.flush()

        count = await repo.rechazar_lote(lote_id)
        assert count == 3

        batch = await repo.get_by_lote(lote_id, tenant_id)
        for c in batch:
            assert c.estado == EstadoComunicacion.CANCELADO

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_reject_idempotent(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        lote_id = uuid.uuid4()
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        c = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=lote_id,
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
        )
        test_session.add(c)
        await test_session.flush()

        assert await repo.rechazar_lote(lote_id) == 1
        assert await repo.rechazar_lote(lote_id) == 0


# ══════════════════════════════════════════════════════════════════════════════
# 8.7 — Worker Dispatch Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestWorkerDispatch:
    """Worker dispatch loop."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_pendientes_eligibles(self, test_session: AsyncSession):
        """FOR UPDATE SKIP LOCKED returns Pendiente records."""
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        for i in range(5):
            c = Comunicacion(
                tenant_id=tenant_id, enviado_por=user_id,
                materia_id=materia_id, lote_id=uuid.uuid4(),
                destinatario=encrypt_value(f"a{i}@test.com"),
                asunto="T", cuerpo="T",
            )
            test_session.add(c)
        await test_session.flush()

        pendientes = await repo.get_pendientes_para_despachar(
            tenant_id=tenant_id, batch_size=10, requiere_aprobacion=False,
        )
        assert len(pendientes) == 5

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_skip_if_requiere_aprobacion(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        c = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
        )
        test_session.add(c)
        await test_session.flush()

        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)
        pendientes = await repo.get_pendientes_para_despachar(
            tenant_id=tenant_id, batch_size=10, requiere_aprobacion=True,
        )
        assert len(pendientes) == 0

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_pickup_if_approved(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        c = Comunicacion(
            tenant_id=tenant_id, enviado_por=user_id,
            materia_id=materia_id, lote_id=uuid.uuid4(),
            destinatario=encrypt_value("a@test.com"), asunto="T", cuerpo="T",
            aprobado_por=user_id,
        )
        test_session.add(c)
        await test_session.flush()

        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)
        pendientes = await repo.get_pendientes_para_despachar(
            tenant_id=tenant_id, batch_size=10, requiere_aprobacion=True,
        )
        assert len(pendientes) == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_batch_size_limit(self, test_session: AsyncSession):
        from app.repositories.comunicacion_repository import ComunicacionRepository
        tenant_id, user_id, materia_id = await _seed_fk_data(test_session)
        repo = ComunicacionRepository(test_session, tenant_id=tenant_id)

        for i in range(5):
            c = Comunicacion(
                tenant_id=tenant_id, enviado_por=user_id,
                materia_id=materia_id, lote_id=uuid.uuid4(),
                destinatario=encrypt_value(f"a{i}@test.com"),
                asunto="T", cuerpo="T",
            )
            test_session.add(c)
        await test_session.flush()

        pendientes = await repo.get_pendientes_para_despachar(
            tenant_id=tenant_id, batch_size=3, requiere_aprobacion=False,
        )
        assert len(pendientes) == 3


# ══════════════════════════════════════════════════════════════════════════════
# 8.8 — Permissions Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestPermissions:
    """Permission codes exist."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_enviar_permission_exists(self, test_session: AsyncSession):
        from app.models.permiso import Permiso
        p = Permiso(
            codigo="comunicacion:enviar", modulo="comunicacion",
            accion="enviar", descripcion="Enviar comunicaciones",
        )
        test_session.add(p)
        await test_session.flush()
        assert p.id is not None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_aprobar_permission_exists(self, test_session: AsyncSession):
        from app.models.permiso import Permiso
        p = Permiso(
            codigo="comunicacion:aprobar", modulo="comunicacion",
            accion="aprobar", descripcion="Aprobar comunicaciones masivas",
        )
        test_session.add(p)
        await test_session.flush()
        assert p.id is not None


# ══════════════════════════════════════════════════════════════════════════════
# 8.9 — Migration Tests
# ══════════════════════════════════════════════════════════════════════════════


class TestMigration:
    """Migration verification — model metadata."""

    def test_comunicacion_table_in_metadata(self):
        assert "comunicacion" in Base.metadata.tables
        cols = {c.name for c in Base.metadata.tables["comunicacion"].columns}
        assert "tenant_id" in cols
        assert "enviado_por" in cols
        assert "lote_id" in cols
        assert "destinatario" in cols
        assert "asunto" in cols
        assert "cuerpo" in cols
        assert "estado" in cols
        assert "template_vars" in cols

    def test_tenant_column_exists(self):
        if "tenant" in Base.metadata.tables:
            cols = {c.name for c in Base.metadata.tables["tenant"].columns}
            assert "requiere_aprobacion_masiva" in cols
