# syntax=docker/dockerfile:1
# Derived from pqc-gateway/docker/Dockerfile.gateway (see LICENSE).
ARG BASE_IMAGE=docker.io/library/ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b
FROM ${BASE_IMAGE} AS builder
ARG LIBOQS_REF=5a1a854b0dc9f2141bdc771c555ee60c37950183
ARG OQS_PROVIDER_REF=7e9d095aff7967fab9a8ce693e3da5357dc59d58
ARG LIBOQS_PYTHON_VERSION=0.16.0.2
ARG LIBOQS_PYTHON_WHEEL_URL=https://files.pythonhosted.org/packages/f3/6f/5376e65bec5a2f58384ab3cba5af8e2fa89a048701de97858e636ca6ecbf/liboqs_python-0.16.0.2-py3-none-any.whl
ARG LIBOQS_PYTHON_WHEEL_SHA256=8e80da56cd409600a8366c5cf5099acd08eea4c031e4af225b63ba0c53433d76
ARG LIBOQS_ENABLE_CLASSIC_MCELIECE=ON
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates cmake curl git ninja-build patch perl pkg-config \
    python3 python3-wheel \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN curl -fsSL -o openssl.tar.gz \
    https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz \
    && printf '%s  %s\n' 809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03 openssl.tar.gz | sha256sum --check --strict \
    && mkdir openssl && tar -xzf openssl.tar.gz -C openssl --strip-components=1 \
    && cd openssl && ./Configure --prefix=/opt/ossl --openssldir=/opt/ossl/ssl --libdir=lib shared no-tests \
    && make -j"$(nproc)" && make install_sw install_ssldirs
ENV PATH=/opt/ossl/bin:$PATH LD_LIBRARY_PATH=/opt/ossl/lib
COPY docker/fetch-oqs-source.sh docker/enable-x25519-bikel1.sh /usr/local/bin/
RUN sh /usr/local/bin/fetch-oqs-source.sh https://github.com/open-quantum-safe/liboqs.git "$LIBOQS_REF" liboqs \
    && cmake -S liboqs -B liboqs/build -GNinja -DCMAKE_BUILD_TYPE=Release \
       -DCMAKE_INSTALL_PREFIX=/opt/ossl -DCMAKE_INSTALL_LIBDIR=lib \
       -DCMAKE_PREFIX_PATH=/opt/ossl -DOPENSSL_ROOT_DIR=/opt/ossl \
       -DOQS_ENABLE_KEM_CLASSIC_MCELIECE="${LIBOQS_ENABLE_CLASSIC_MCELIECE}" \
       -DBUILD_SHARED_LIBS=ON -DOQS_BUILD_ONLY_LIB=ON -DOQS_USE_OPENSSL=ON \
    && cmake --build liboqs/build && cmake --install liboqs/build
COPY docker/ensure-x25519-bikel1.sh /usr/local/bin/
RUN sh /usr/local/bin/fetch-oqs-source.sh https://github.com/open-quantum-safe/oqs-provider.git "$OQS_PROVIDER_REF" oqs-provider \
    && sh /usr/local/bin/ensure-x25519-bikel1.sh oqs-provider/oqsprov/oqsprov_capabilities.c \
    && cmake -S oqs-provider -B oqs-provider/build -GNinja -DCMAKE_BUILD_TYPE=Release \
       -DCMAKE_PREFIX_PATH=/opt/ossl -DOPENSSL_ROOT_DIR=/opt/ossl -DBUILD_TESTING=OFF \
    && cmake --build oqs-provider/build \
    && mkdir -p /opt/ossl/lib/ossl-modules \
    && cp oqs-provider/build/lib/oqsprovider.so /opt/ossl/lib/ossl-modules/
RUN printf '%s\n' 'openssl_conf = openssl_init' '[openssl_init]' \
    'providers = provider_sect' '[provider_sect]' 'default = default_sect' \
    'oqsprovider = oqsprovider_sect' '[default_sect]' 'activate = 1' \
    '[oqsprovider_sect]' 'module = /opt/ossl/lib/ossl-modules/oqsprovider.so' \
    'activate = 1' > /opt/ossl/ssl/openssl.cnf
COPY docker/liboqs-python-bundled-only.patch /src/
RUN curl -fsSL -o "liboqs_python-${LIBOQS_PYTHON_VERSION}-py3-none-any.whl" "$LIBOQS_PYTHON_WHEEL_URL" \
    && printf '%s  %s\n' "$LIBOQS_PYTHON_WHEEL_SHA256" "liboqs_python-${LIBOQS_PYTHON_VERSION}-py3-none-any.whl" | sha256sum --check --strict \
    && python3 -m wheel unpack "liboqs_python-${LIBOQS_PYTHON_VERSION}-py3-none-any.whl" \
    && patch --batch --forward --fuzz=0 --no-backup-if-mismatch -d "liboqs_python-${LIBOQS_PYTHON_VERSION}" -p1 < liboqs-python-bundled-only.patch \
    && mkdir /wheels \
    && python3 -m wheel pack "liboqs_python-${LIBOQS_PYTHON_VERSION}" -d /wheels

FROM ${BASE_IMAGE} AS runtime
ARG LIBOQS_REF=5a1a854b0dc9f2141bdc771c555ee60c37950183
ARG OQS_PROVIDER_REF=7e9d095aff7967fab9a8ce693e3da5357dc59d58
ARG LIBOQS_VERSION=0.16.0
ARG LIBOQS_PYTHON_VERSION=0.16.0.2
ARG LIBOQS_ENABLE_CLASSIC_MCELIECE=ON
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3 python3-venv \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/ossl /opt/ossl
RUN rm -rf /opt/ossl/ssl/certs && ln -s /etc/ssl/certs /opt/ossl/ssl/certs \
    && ln -sf /etc/ssl/certs/ca-certificates.crt /opt/ossl/ssl/cert.pem
ENV PATH=/opt/venv/bin:/opt/ossl/bin:$PATH LD_LIBRARY_PATH=/opt/ossl/lib \
    OPENSSL_CONF=/opt/ossl/ssl/openssl.cnf OPENSSL_MODULES=/opt/ossl/lib/ossl-modules \
    PQC_LIBOQS_REF=${LIBOQS_REF} PQC_OQS_PROVIDER_REF=${OQS_PROVIDER_REF} \
    PQC_DECLARED_CLASSIC_MCELIECE=${LIBOQS_ENABLE_CLASSIC_MCELIECE} \
    PQC_EXPECTED_LIBOQS_VERSION=${LIBOQS_VERSION} PQC_EXPECTED_LIBOQS_PYTHON_VERSION=${LIBOQS_PYTHON_VERSION}
RUN --network=none --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    /usr/bin/python3 -m venv /opt/venv \
    && python3 -m pip --disable-pip-version-check install --no-index --no-deps \
       "/wheels/liboqs_python-${LIBOQS_PYTHON_VERSION}-py3-none-any.whl" \
    && python3 -m pip check \
    && python3 -m pip uninstall --yes pip
COPY docker/check-runtime-provider.sh /usr/local/bin/check-runtime-provider
COPY docker/check-runtime-python.py /usr/local/bin/check-runtime-python.py
RUN --network=none openssl version \
    && sh /usr/local/bin/check-runtime-provider \
    && python3 --version \
    && python3 -I /usr/local/bin/check-runtime-python.py
WORKDIR /work
CMD ["bash"]
