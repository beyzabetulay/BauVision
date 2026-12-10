FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS builder
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
WORKDIR /build
RUN python -m venv /opt/venv
COPY requirements-runtime.lock ./
RUN /opt/venv/bin/python -m pip install --only-binary=:all: --index-url https://pypi.org/simple setuptools==84.2.1 -r requirements-runtime.lock
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN /opt/venv/bin/python -m pip install --no-deps --no-build-isolation . && /opt/venv/bin/python -m pip check

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS runtime
# Distribution packages receive security updates at rebuild time; record actual
# versions with dpkg-query. Python/native wheels and base images are pinned.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg tesseract-ocr tesseract-ocr-eng libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 baufortschritt \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /tmp baufortschritt \
    && mkdir -p /var/lib/baufortschritt && chown 10001:10001 /var/lib/baufortschritt
ENV PATH=/opt/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HOME=/tmp OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    BAUFORTSCHRITT_ENV=development BAUFORTSCHRITT_CONTAINER_MODE=demo
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY backend/__init__.py backend/container.py ./backend/
COPY backend/app/ ./backend/app/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2).read()"]
CMD ["python", "-m", "backend.container"]
