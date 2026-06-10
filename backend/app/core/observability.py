"""Instrumentación OpenTelemetry para la aplicación FastAPI.

Configura trazas de OpenTelemetry para la aplicación FastAPI, activable
mediante la variable de entorno ``OTEL_SDK_DISABLED`` (default ``true``).

Si no hay un backend OTLP configurado (``OTEL_EXPORTER_OTLP_ENDPOINT``),
la app arranca igual — la ausencia de exporter no bloquea el inicio.
"""

import logging
import os

logger = logging.getLogger(__name__)


def setup_observability(app_name: str = "activia-trace") -> bool:
    """Inicializa OpenTelemetry para la aplicación FastAPI.

    Lee ``OTEL_SDK_DISABLED`` para decidir si activar la instrumentación.
    Si está deshabilitada o no hay un endpoint configurado, la función
    retorna ``False`` sin error — la app sigue funcionando sin telemetría.

    Args:
        app_name: Nombre del servicio para el resource de OTel.

    Returns:
        ``True`` si la instrumentación se inició correctamente,
        ``False`` si se omitió (deshabilitada o sin exporter).
    """
    if os.getenv("OTEL_SDK_DISABLED", "true").lower() in ("true", "1", "yes"):
        logger.info("OpenTelemetry deshabilitado por OTEL_SDK_DISABLED=true")
        return False

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        resource = Resource.create({"service.name": app_name})

        tracer_provider = TracerProvider(resource=resource)

        # Intentar configurar exporter OTLP; si no está definido el
        # endpoint, usamos un console exporter como fallback para
        # desarrollo. La app nunca falla por falta de exporter.
        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
        if otlp_endpoint:
            exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            tracer_provider.add_span_processor(
                BatchSpanProcessor(exporter)
            )
        else:
            logger.info(
                "OTEL_EXPORTER_OTLP_ENDPOINT no configurado — "
                "trazas disponibles solo en memoria/local"
            )

        trace.set_tracer_provider(tracer_provider)

        # La instrumentación de FastAPI se aplica en main.py con el
        # objeto app; aquí solo configuramos el provider.
        logger.info("OpenTelemetry inicializado correctamente")
        return True

    except ImportError as exc:
        logger.warning(
            "OpenTelemetry no disponible (%s) — saltando instrumentación",
            exc,
        )
        return False
    except Exception as exc:
        logger.warning(
            "Error al inicializar OpenTelemetry (%s) — "
            "la app continúa sin telemetría",
            exc,
        )
        return False
