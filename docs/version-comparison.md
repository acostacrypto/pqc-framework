# Comparing liboqs versions on amd64

This procedure compares two **library and binding combinations** on the same
machine. It does not isolate the effect of liboqs alone: both the native
library and its Python binding change. The results are exploratory performance
measurements, not a security assessment.

## Build the two profiles

From the repository root, build the default 0.16 profile and the separate,
pinned 0.17 profile:

```sh
docker build --platform linux/amd64 -t pqc-framework:oqs-0.16-amd64 .
sh docker/build-oqs-017-amd64.sh
```

The defaults use liboqs 0.16.0 and liboqs-python 0.16.0.2. The script fixes
liboqs 0.17.0 by commit and verifies the official liboqs-python 0.17.0 wheel
by SHA-256. Both builds patch the binding to load only the included native
library, and check the library path, reported versions and an ML-KEM round
trip without network access. Both use the same OpenSSL source reference.
The 0.17 profile uses an **unreleased** oqs-provider development commit
`976b509599a3051910881a82269281aff32061be`, because the 0.12.0 provider
fails to compile against liboqs 0.17. The 0.16 profile retains oqs-provider
0.12.0. Provider changes are an additional experimental confounder, even though
the benchmark calls liboqs through its Python binding; this is not a pure
single-variable comparison. Neither provider configuration is validated for
production or TLS interoperability.

Classic McEliece is explicitly enabled in both builds for experimental
comparison. The upstream 0.17 release disables it by default and announces
its removal in 0.18; this project remains a research environment, not a
production recommendation. The default selection excludes the 0.17
`ML-DSA-*-extmu` variants, whose precomputed-message interface differs from
the ordinary message-based operation measured here.

The two tags are separate and do not replace existing images or results. The
base image and source references are pinned, but APT packages and Dockerfile
frontend are not; the builds need not be bit-identical. Record the local image
IDs as additional provenance:

```sh
docker image inspect pqc-framework:oqs-0.16-amd64 --format '{{.Id}} {{.Architecture}}'
docker image inspect pqc-framework:oqs-0.17-amd64 --format '{{.Id}} {{.Architecture}}'
```

On a local amd64 test, both profiles built successfully and exposed the same
34 default variants, including all 10 Classic McEliece variants. This is an
observation about those specific builds, not a guarantee for other platforms
or future library versions. The 0.17 profile passed offline functional checks,
including failure without a native library and without an automatic download.

## Run an initial pilot

Inspect enabled mechanisms on **both** images before selecting the same
algorithms. Names or available variants may differ between versions:

```sh
docker run --rm --network none pqc-framework:oqs-0.16-amd64 python3 -c \
  'import oqs; print("KEM:", *oqs.get_enabled_kem_mechanisms(), sep="\n"); print("Signatures:", *oqs.get_enabled_sig_mechanisms(), sep="\n")'
docker run --rm --network none pqc-framework:oqs-0.17-amd64 python3 -c \
  'import oqs; print("KEM:", *oqs.get_enabled_kem_mechanisms(), sep="\n"); print("Signatures:", *oqs.get_enabled_sig_mechanisms(), sep="\n")'
```

For a short functional pilot, the example below selects the same KEM and
signature on each version. If either is unavailable, stop and explicitly
choose a different common pair; do not silently substitute algorithms.

```sh
mkdir -p results
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:oqs-0.16-amd64 \
  python3 -m pqc_framework run --algorithm ML-KEM-768 --algorithm ML-DSA-65 \
  --repetitions 5 --warmup 1 --output results
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:oqs-0.17-amd64 \
  python3 -m pqc_framework run --algorithm ML-KEM-768 --algorithm ML-DSA-65 \
  --repetitions 5 --warmup 1 --output results
```

Record both printed run IDs and confirm both statuses are `completed`. Replace
the placeholders below with those IDs:

```sh
docker run --rm --network none -v "$PWD:/work:ro" -w /work \
  pqc-framework:oqs-0.16-amd64 python3 -m pqc_framework compare \
  results/RUN_016 results/RUN_017
```

Five repetitions check the workflow, not statistical confidence. For a
substantive experiment, agree on the common algorithms, operations, warmups,
repetitions, message and ordering in advance. Run at least 100 measured
repetitions per operation when resources permit, repeat runs, and consider
alternating order to expose time-dependent drift. Each run records its own
configuration and environment; inspect these and document workload, hardware,
frequency controls, software references and any failures.

The comparison is descriptive, not a significance test or proof of causality.
Different build dependencies, compiler settings, CPU load, time of execution
and binding changes can confound results. Keep the raw data and report
unmatched algorithms, missing observations and limitations; do not imply
that a performance change measures a change in cryptographic security.
