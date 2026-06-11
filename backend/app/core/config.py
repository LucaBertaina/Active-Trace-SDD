"""Configuración tipada del backend.

Expone un objeto ``Settings`` (Pydantic v2 / pydantic-settings) que carga
variables de entorno desde un archivo ``.env`` y las valida en el arranque.
"""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración global de activia-trace.

    Se instancia una vez al arrancar la aplicación. Si falta una variable
    requerida o su valor es inválido, la validación falla en el constructor
    e impide que la app inicie.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    # --- PostgreSQL ---
    DATABASE_URL: str = Field(
        description="Conexión async a PostgreSQL vía asyncpg",
    )

    # --- JWT ---
    SECRET_KEY: str = Field(
        min_length=32,
        description="Secreto para firmar JWT (mín. 32 caracteres)",
    )

    # --- AES-256 ---
    ENCRYPTION_KEY: str = Field(
        min_length=32,
        max_length=32,
        description="Clave AES-256 para cifrado en reposo (exactamente 32 caracteres)",
    )

    @field_validator("ENCRYPTION_KEY")
    @classmethod
    def encryption_key_must_be_exactly_32(cls, v: str) -> str:
        """Valida que la clave de encriptación tenga exactamente 32 caracteres."""
        if len(v) != 32:
            raise ValueError(
                "ENCRYPTION_KEY debe tener exactamente 32 caracteres "
                f"(recibió {len(v)})"
            )
        return v

    # --- Tokens ---
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=15,
        ge=1,
        description="Minutos de validez del access token JWT",
    )

    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        ge=1,
        description="Días de validez del refresh token JWT",
    )

    RECOVERY_TOKEN_EXPIRE_MINUTES: int = Field(
        default=15,
        ge=1,
        description="Minutos de validez del token de recuperación de contraseña",
    )

    TEMP_TOKEN_EXPIRE_MINUTES: int = Field(
        default=5,
        ge=1,
        description="Minutos de validez del temp token para 2FA gate",
    )

    # --- 2FA ---
    TOTP_ISSUER_NAME: str = Field(
        default="activia-trace",
        description="Nombre del issuer para el provisioning URI de TOTP",
    )

    # --- Moodle sync ---
    MOODLE_SYNC_INTERVAL_HOURS: int = Field(
        default=6,
        ge=1,
        description="Horas entre ciclos de sincronización periódica con Moodle",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia singleton de ``Settings``.

    La primera llamada crea la instancia (validando todo el entorno); las
    siguientes devuelven la misma instancia cacheada.
    """
    return Settings()
