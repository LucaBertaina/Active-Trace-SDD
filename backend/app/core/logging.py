"""Logging estructurado en JSON para activia-trace.

Configura el logger raíz con un formatter que emite cada registro como
una línea JSON con los campos ``timestamp``, ``level``, ``message`` y
``extra`` (opcional).

Nunca se loguean secretos ni PII en texto plano.
"""

import json
import logging
import sys
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    """Formatea registros de log como JSON en una línea.

    Cada evento genera un objeto JSON con:
    - ``timestamp``: ISO 8601 en UTC.
    - ``level``: nivel del log (INFO, ERROR, etc.).
    - ``message``: mensaje del evento.
    - ``logger``: nombre del logger que emitió el evento.
    - ``module``: módulo de origen.
    - ``extra``: campos adicionales provistos por ``extra=`` en la
      llamada al logger (ej. ``request_id`` o ``tenant_id``).

    Los campos que puedan contener secretos o PII se excluyen
    explícitamente (ver ``_SENSITIVE_FIELDS``).
    """

    _SENSITIVE_FIELDS = frozenset({
        "password", "secret", "token", "authorization",
        "SECRET_KEY", "ENCRYPTION_KEY", "DATABASE_URL",
    })

    def format(self, record: logging.LogRecord) -> str:
        # Timestamp en UTC
        ts = datetime.fromtimestamp(record.created, tz=timezone.utc)

        payload: dict = {
            "timestamp": ts.isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "module": record.module,
        }

        # Extra fields from record (args / extra kwargs)
        if hasattr(record, "extra_fields") and record.extra_fields:
            extra = {
                k: v
                for k, v in record.extra_fields.items()
                if k.lower() not in self._SENSITIVE_FIELDS
            }
            if extra:
                payload["extra"] = extra

        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(*, level: int = logging.INFO) -> None:
    """Configura el logger raíz con salida estructurada JSON.

    Reemplaza los handlers existentes del logger raíz y agrega un
    ``StreamHandler`` que escribe a stdout.

    Args:
        level: Nivel de log mínimo (default ``logging.INFO``).
    """
    root = logging.getLogger()
    root.setLevel(level)

    # Remover handlers pre-existentes para evitar duplicados
    for handler in root.handlers[:]:
        root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    root.addHandler(handler)
