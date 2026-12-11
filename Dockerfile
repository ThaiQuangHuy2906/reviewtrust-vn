# Verified OCI index: reproducibility/b11/base_image.json. Build the staged context only.
FROM python:3.11-slim-bookworm@sha256:a83ba18aef0f865b1a4a611c2cf460fe446f2795673bbb9fe43be570439e3b39
# Bookworm security updates for the package families recorded in D-128.
RUN apt-get update && apt-get install -y --no-install-recommends --no-remove \
    bsdutils=1:2.38.1-5+deb12u4 \
    libc-bin=2.36-9+deb12u15 libc6=2.36-9+deb12u15 \
    libblkid1=2.38.1-5+deb12u4 libmount1=2.38.1-5+deb12u4 \
    libpam-modules=1.5.2-6+deb12u3 libpam-modules-bin=1.5.2-6+deb12u3 \
    libpam-runtime=1.5.2-6+deb12u3 libpam0g=1.5.2-6+deb12u3 \
    libsmartcols1=2.38.1-5+deb12u4 libuuid1=2.38.1-5+deb12u4 \
    libzstd1=1.5.4+dfsg2-5+deb12u1 mount=2.38.1-5+deb12u4 \
    openjdk-17-jre-headless=17.0.21.1+2-1~deb12u1 \
    util-linux=2.38.1-5+deb12u4 util-linux-extra=2.38.1-5+deb12u4 \
    zlib1g=1:1.2.13.dfsg-1+deb12u1 \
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
# Setuptools provides the wheel builder. Keep test-only credentials out of the install layer.
RUN printf '%s\n' \
    'pip==26.3.1 --hash=sha256:5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb' \
    'setuptools==84.2.1 --hash=sha256:ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2' \
    | python -m pip install --no-cache-dir --only-binary=:all: --require-hashes --no-deps -r /dev/stdin \
    && python -m pip uninstall --yes wheel \
    && python -m pip install --no-cache-dir --no-build-isolation -r requirements-serving.lock \
    && rm -f /usr/local/lib/python3.11/site-packages/transformers/testing_utils.py \
             /usr/local/lib/python3.11/site-packages/transformers/__pycache__/testing_utils.*.pyc \
    && rm -r /usr/local/lib/python3.11/ensurepip \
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
