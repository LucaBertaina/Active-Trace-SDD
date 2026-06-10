"""Tests for app.core.config.Settings — configuración tipada del backend."""

import os
from contextlib import contextmanager

import pytest
from pydantic import ValidationError


@contextmanager
def env_context(vars_to_set: dict[str, str], vars_to_clear: list[str] | None = None):
    """Context manager que establece/envía vars de entorno temporalmente."""
    old_env = {}
    cleared = {}

    # Save and set
    for key, value in vars_to_set.items():
        old_env[key] = os.environ.get(key)
        os.environ[key] = value

    # Save and clear
    if vars_to_clear:
        for key in vars_to_clear:
            cleared[key] = os.environ.pop(key, None)

    try:
        yield
    finally:
        # Restore
        for key, value in old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        for key, value in cleared.items():
            if value is not None:
                os.environ[key] = value


VALID_ENV = {
    "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost:5432/db",
    "SECRET_KEY": "a" * 32,
    "ENCRYPTION_KEY": "b" * 32,
    "ACCESS_TOKEN_EXPIRE_MINUTES": "15",
}


class TestSettingsInstantiation:
    """Suite: Settings se instancia con entorno válido y falla con entorno inválido."""

    def test_valid_env_creates_settings(self):
        """WHEN todas las variables requeridas están presentes y son válidas
        THEN Settings se instancia exitosamente con valores tipados."""
        from app.core.config import Settings

        with env_context(VALID_ENV):
            settings = Settings()

        assert settings.DATABASE_URL == VALID_ENV["DATABASE_URL"]
        assert settings.SECRET_KEY == VALID_ENV["SECRET_KEY"]
        assert settings.ENCRYPTION_KEY == VALID_ENV["ENCRYPTION_KEY"]
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15

    def test_access_token_default_when_not_set(self):
        """WHEN no se provee ACCESS_TOKEN_EXPIRE_MINUTES
        THEN Settings adopta el valor por defecto de 15 minutos."""
        from app.core.config import Settings

        env = {k: v for k, v in VALID_ENV.items() if k != "ACCESS_TOKEN_EXPIRE_MINUTES"}
        with env_context(env):
            settings = Settings()

        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15

    def test_missing_required_var_raises_error(self):
        """WHEN falta una variable requerida
        THEN la validación falla con ValidationError."""
        from app.core.config import Settings

        # Probar cada variable requerida una por una
        required_vars = ["DATABASE_URL", "SECRET_KEY", "ENCRYPTION_KEY"]
        for var in required_vars:
            env = {k: v for k, v in VALID_ENV.items() if k != var}
            # Limpiar explícitamente la variable ausente del entorno
            # y deshabilitar .env para que no provea valores fallback
            with env_context(env, vars_to_clear=[var]), pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)
            assert var in str(exc_info.value), (
                f"El error debería mencionar '{var}'"
            )

    def test_invalid_access_token_type_raises_error(self):
        """WHEN ACCESS_TOKEN_EXPIRE_MINUTES tiene un valor no numérico
        THEN la validación falla con ValidationError."""
        from app.core.config import Settings

        env = dict(VALID_ENV)
        env["ACCESS_TOKEN_EXPIRE_MINUTES"] = "not-a-number"
        with env_context(env), pytest.raises(ValidationError):
            Settings()

    def test_short_secret_key_raises_error(self):
        """WHEN SECRET_KEY tiene menos de 32 caracteres
        THEN la validación falla con ValidationError."""
        from app.core.config import Settings

        env = dict(VALID_ENV)
        env["SECRET_KEY"] = "too-short"
        with env_context(env), pytest.raises(ValidationError) as exc_info:
            Settings()
        assert "SECRET_KEY" in str(exc_info.value)

    def test_wrong_length_encryption_key_raises_error(self):
        """WHEN ENCRYPTION_KEY no tiene exactamente 32 caracteres
        THEN la validación falla con ValidationError."""
        from app.core.config import Settings

        # Probar longitud incorrecta (31 y 33)
        for bad_key in ["a" * 31, "a" * 33]:
            env = dict(VALID_ENV)
            env["ENCRYPTION_KEY"] = bad_key
            with env_context(env), pytest.raises(ValidationError) as exc_info:
                Settings()
            assert "ENCRYPTION_KEY" in str(exc_info.value)
