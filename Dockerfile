# ===========================================================================
# BASE IMAGE PINNING
# ---------------------------------------------------------------------------
# Using a floating tag (python:3.12-slim) means the base image can change
# silently between builds, breaking reproducibility and introducing unknown
# CVEs. Pin to a digest for production builds.
#
# To get the current digest run:
#   docker pull python:3.12-slim
#   docker inspect python:3.12-slim --format '{{index .RepoDigests 0}}'
#
# Then replace the FROM lines below with, e.g.:
#   FROM python:3.12-slim@sha256:<digest> AS builder
# ===========================================================================

# ── Stage 1: dependency builder ─────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install system build dependencies needed by some Python packages
# (e.g. cffi requires gcc, cryptography requires libssl headers).
# These stay in the builder only — they are NOT copied to the runtime image,
# keeping the final image lean.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps into an isolated prefix so we can copy them cleanly
# to the runtime stage without carrying build tools or the apt cache.
COPY requirements.txt .
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt


# ── Stage 2: lean runtime image ─────────────────────────────────────────────
FROM python:3.12-slim

# ---------------------------------------------------------------------------
# System runtime dependencies
# ---------------------------------------------------------------------------
# tesseract-ocr : required binary backend for pytesseract (OCR tooling).
#                 Without it every pytesseract call raises TesseractNotFoundError.
# curl          : used by the HEALTHCHECK below — far lighter than spawning a
#                 full Python interpreter per health-check interval.
# ---------------------------------------------------------------------------
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Non-root user — principle of least privilege.
# The MCP server has no reason to run as root.
RUN useradd --create-home --shell /bin/sh mcpuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy the full project (server.py + plugin packages)
COPY src/server.py .
COPY src/tools/      ./tools/
COPY src/resources/  ./resources/
COPY src/prompts/    ./prompts/

# Switch to non-root before the HEALTHCHECK and CMD so they also run
# as the unprivileged user.
USER mcpuser

# Cloud hosts (Railway, Render, Fly.io) inject $PORT at runtime.
# Default to 8000 for local Docker runs.
ENV PORT=8000

# Use a concrete default port rather than the variable so that tooling that
# reads EXPOSE at build time (e.g. docker inspect, IDE integrations) sees a
# real number. The CMD still honours the runtime $PORT variable.
EXPOSE 8000

# ---------------------------------------------------------------------------
# Health check (Dockerfile-level)
# ---------------------------------------------------------------------------
# Defined here — not only in docker-compose — so that cloud platforms that
# run the image directly (Railway, Fly.io, Render, ECS) also get liveness
# probing without needing compose.
# curl is preferred over `python -c "import urllib.request; ..."` because it
# starts in ~5 ms vs ~50–80 ms for a Python interpreter cold-start.
# ---------------------------------------------------------------------------
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:${PORT}/health || exit 1

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
# WEB_CONCURRENCY is respected by Gunicorn/Uvicorn conventions and is
# injected automatically by some cloud platforms (e.g. Heroku, Render).
# Falls back to 2 workers when not set, which is a safe default for
# most deployment sizes.
#
# --timeout-graceful-shutdown 30 gives in-flight tool executions up to 30 s
# to complete before the worker is forcibly terminated on SIGTERM.
# ---------------------------------------------------------------------------
CMD uvicorn \
      --factory \
      "server:create_app" \
      --host 0.0.0.0 \
      --port ${PORT} \
      --workers ${WEB_CONCURRENCY:-2} \
      --log-level info \
      --timeout-graceful-shutdown 30