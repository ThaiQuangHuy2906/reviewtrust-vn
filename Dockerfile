# Verified OCI index: reproducibility/b11/base_image.json. Build the staged context only.
FROM python:3.11-slim-bookworm@sha256:a83ba18aef0f865b1a4a611c2cf460fe446f2795673bbb9fe43be570439e3b39
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 viettrust && useradd --uid 10001 --gid 10001 --no-create-home viettrust
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 \
    VIETTRUST_BUNDLE=/app/models/runtime VIETTRUST_BUNDLE_MODE=release \
    VIETTRUST_ENABLE_PRODUCT_IMPORT=0 PORT=8080
COPY requirements-serving.lock Dockerfile .dockerignore ./
RUN python -m pip install --no-cache-dir --only-binary=:all: setuptools==84.2.1 wheel==0.48.0 \
    && python -m pip install --no-cache-dir --no-build-isolation -r requirements-serving.lock \
    && python -m pip check
COPY src/ ./src/
COPY configs/ ./configs/
COPY web/ ./web/
COPY models/ ./models/
COPY runtime-manifest.json ./runtime-manifest.json
USER 10001:10001
# Verify staged bytes at build time as well as model/resource checks at readiness.
RUN python -m reviewtrust.serving.container --verify-only
EXPOSE 8080
HEALTHCHECK --start-period=120s --interval=30s --timeout=5s \
    CMD python -m reviewtrust.serving.container --healthcheck
CMD ["python", "-m", "reviewtrust.serving.container"]
