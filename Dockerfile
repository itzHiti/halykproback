# syntax=docker/dockerfile:1

###############################################################################
# Builder — install the project (and its deps) into an isolated virtualenv.
###############################################################################
FROM python:3.12-slim AS builder

# Bundle the OpenAI client too: docker build --build-arg INSTALL_AI=true .
# Left off by default — the app has a deterministic AI fallback (see config).
ARG INSTALL_AI=false

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Self-contained venv we can copy wholesale into the runtime image.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /src

# Packaging metadata + source. setuptools needs the package present to build the
# wheel (pyproject.toml -> packages.find includes "app*").
COPY pyproject.toml ./
COPY app ./app

RUN pip install --upgrade pip \
 && if [ "$INSTALL_AI" = "true" ]; then pip install "."[ai]; else pip install "."; fi


###############################################################################
# Runtime — slim image with only the venv (no build tools, no source tree).
###############################################################################
FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    # Persist the SQLite DB and uploads under /data (declared a volume below).
    # Four slashes => absolute path: sqlite:////data/... -> /data/halyk_pro.sqlite
    DATABASE_URL=sqlite:////data/halyk_pro.sqlite \
    UPLOADS_DIR=/data/uploads \
    AUTH_REQUIRED=true

# The app package lives inside the venv (installed in the builder stage).
COPY --from=builder /opt/venv /opt/venv

# Non-root user that owns the writable data directory.
RUN useradd --create-home --uid 10001 appuser \
 && mkdir -p /data/uploads \
 && chown -R appuser:appuser /data
USER appuser

WORKDIR /data
VOLUME ["/data"]
EXPOSE 8000

# Hit the app's own health endpoint with the stdlib (no curl in slim).
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health').status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
