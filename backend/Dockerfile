# =============================================================================
# Dockerfile multi-stage para activia-trace backend
# Convención Easypanel: builder + runtime slim, sin toolchain de build en runtime
# =============================================================================
# Stage 1: builder — instala dependencias
# =============================================================================
FROM python:3.13-slim AS builder

WORKDIR /build

# Copy only dependency definition first (capa de caché)
COPY pyproject.toml ./

# Install build dependencies and project deps into a local prefix
RUN pip install --no-cache-dir --user --upgrade pip && \
    pip install --no-cache-dir --user ".[test]"

# =============================================================================
# Stage 2: runtime — imagen mínima para producción
# =============================================================================
FROM python:3.13-slim AS runtime

# Create non-root user (seguridad)
RUN groupadd --gid 1001 activia && \
    useradd --uid 1001 --gid activia --shell /bin/bash --create-home activia

WORKDIR /app

# Copy installed deps from builder
COPY --from=builder /root/.local /home/activia/.local

# Copy application code
COPY app/ ./app/
COPY alembic.ini ./
COPY alembic/ ./alembic/

# Ensure local bin is on PATH
ENV PATH=/home/activia/.local/bin:$PATH \
    PYTHONPATH=/app:$PYTHONPATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Runtime: non-root
USER activia

# Healthcheck (requiere DB para full readiness, pero el endpoint nunca crashea)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

EXPOSE 8000

# Por defecto arranca la API. El worker usa un comando distinto en compose.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
