# PQC Framework

An experimental framework for reproducible performance benchmarking of
post-quantum key encapsulation mechanisms and digital signatures.

The project is at an early stage: the benchmark runner, statistical analysis,
and automated reports have not yet been implemented.

## Planned scope

- Measure key generation, encapsulation and decapsulation for KEMs, and key
  generation, signing and verification for signature algorithms.
- Record individual observations and environment metadata for reproducibility.
- Produce statistical summaries and an automated report.
- Support at least four available algorithms with at least 30 measured
  repetitions per operation in the initial release.

Algorithm availability depends on the installed library version and build
configuration. Performance measurements do not establish security.

## Current environment

The repository currently contains a container build recipe with Python,
OpenSSL, liboqs, oqs-provider and liboqs-python. The binding is installed in
`/opt/venv` and loads only `/opt/ossl/lib/liboqs.so`; if that library is
missing, the import fails instead of downloading another copy.

| Component | Version and source | Upstream license |
| --- | --- | --- |
| Ubuntu and system packages | Ubuntu 24.04 base pinned by digest; APT packages are not pinned | Varies by package |
| OpenSSL | 3.5.10, official source archive verified by SHA-256 | Apache-2.0 |
| liboqs | 0.16.0, pinned source commit | MIT in general; third-party modules have their own notices |
| oqs-provider | 0.12.0, pinned source commit | MIT |
| liboqs-python | 0.16.0.2, official wheel verified by SHA-256 | MIT |

The build applies a local patch to the binding's loader and installs the
modified wheel without network access. Another local script enables the
X25519-BIKE-L1 TLS group in the provider; OpenSSL configuration activates both
the default and OQS providers. The build checks library versions and an
ML-KEM-768 round trip without network access. This smoke test is not a
replacement for upstream test suites and does not verify TLS negotiation.

This is not an exhaustive inventory of third-party licenses. Review and
include the required notices before redistributing the resulting environment.
The Dockerfile frontend is resolved by tag, APT packages are not pinned, and
build arguments can override base and source references; rebuilding therefore
does not guarantee bit-identical results. Record hardware, host environment,
software versions and system load when measuring performance.

This is a research and education environment, not a production configuration.
Do not use real secrets. The included experimental libraries require careful
evaluation before any production use.

## License

See [LICENSE](LICENSE).
