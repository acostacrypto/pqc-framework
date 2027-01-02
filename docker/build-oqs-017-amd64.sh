#!/bin/sh
# Build the pinned 0.17 comparison profile without modifying the 0.16 image.
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
image=${1:-pqc-framework:oqs-0.17-amd64}

docker build --platform linux/amd64 \
    --build-arg LIBOQS_REF=53cad902c0e2b9104de2497c0cf2c86d1f6a2b83 \
    --build-arg OQS_PROVIDER_REF=976b509599a3051910881a82269281aff32061be \
    --build-arg LIBOQS_VERSION=0.17.0 \
    --build-arg LIBOQS_PYTHON_VERSION=0.17.0 \
    --build-arg LIBOQS_PYTHON_WHEEL_URL=https://files.pythonhosted.org/packages/82/7f/941738064f88baedb11e33d05ff920f547d65b45ddc0b9ce06ca01baf97c/liboqs_python-0.17.0-py3-none-any.whl \
    --build-arg LIBOQS_PYTHON_WHEEL_SHA256=1a640bdc77ebd8a8bf164b01e4412a19c1a1edaf8011213a5278444031c131fe \
    --tag "$image" \
    --file "$project_dir/Dockerfile" "$project_dir"
